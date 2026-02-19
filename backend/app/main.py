"""FastAPI application for MCP chat application."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.config import config
from app.mcp.server import mcp_server
from app.mcp.transport import SSETransport
from app.mcp.protocol import (
    JSONRPCResponse,
    JSONRPCError,
    MCPErrorCode,
)
from app.approval import approval_store
from app.auth.router import auth_router
from app.bookings.router import bookings_router
from app.auth.dependencies import get_current_user
from app.database.models import User
from app.database.connection import init_db, close_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    """Chat message from frontend."""

    message: str
    conversation_history: list[dict] | None = None


class ApprovalDecision(BaseModel):
    """User's approval decision for a tool execution."""

    request_id: str
    approved: bool


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Validate configuration on startup
    is_valid, error = config.validate()
    if not is_valid:
        logger.error(f"❌ Invalid configuration: {error}")
        raise ValueError(f"Invalid configuration: {error}")

    # Initialize database
    try:
        await init_db()
        logger.info("✅ Database initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        # Don't fail startup - allow running without DB for development
        logger.warning(
            "⚠️  Continuing without database - flight features will be limited"
        )

    logger.info("=" * 60)
    logger.info("🚀 MCP Chat Server Starting")
    logger.info("=" * 60)
    logger.info(f"📍 Server: {config.HOST}:{config.PORT}")
    logger.info(f"🌐 Frontend URL: {config.FRONTEND_URL}")
    logger.info(f"🤖 Model: {config.DEFAULT_MODEL}")
    logger.info(f"🔧 Available tools: {len(mcp_server.get_tools())}")
    for tool in mcp_server.get_tools():
        logger.info(f"   - {tool.name}: {tool.description}")
    logger.info("=" * 60)

    yield

    logger.info("🛑 MCP Chat Server shutting down")
    await close_db()


# Create FastAPI app
app = FastAPI(
    title="MCP Chat Application",
    description="Chat application with MCP tool support via OpenRouter",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        config.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,  # Important for cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include auth router
app.include_router(auth_router)
app.include_router(bookings_router)


@app.get("/")
async def root():
    """Health check endpoint."""
    logger.debug("Health check requested")
    return {"status": "ok", "service": "MCP Chat Application", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    logger.debug("Health status requested")
    return {"status": "healthy"}


@app.post("/api/mcp")
async def mcp_endpoint(request: Request):
    """Handle MCP JSON-RPC requests.

    This endpoint accepts JSON-RPC 2.0 requests for:
    - tools/list: List available tools
    - tools/call: Execute a tool
    - ping: Health check
    """
    logger.info("📨 Received MCP JSON-RPC request")

    try:
        jsonrpc_request = await SSETransport.parse_request(request)
        logger.info(f"   Method: {jsonrpc_request.method}")
        logger.debug(f"   Request ID: {jsonrpc_request.id}")
        if jsonrpc_request.params:
            logger.debug(f"   Params: {jsonrpc_request.params}")

        response = await mcp_server.handle_request(jsonrpc_request)

        if response.error:
            logger.warning(
                f"⚠️  MCP Error: {response.error.code} - {response.error.message}"
            )
        else:
            logger.info(f"✅ MCP Response sent successfully")

        return response.model_dump()

    except ValueError as e:
        logger.error(f"❌ Parse error: {str(e)}")
        return JSONRPCResponse(
            id=None, error=JSONRPCError(code=MCPErrorCode.PARSE_ERROR, message=str(e))
        ).model_dump()
    except Exception as e:
        logger.error(f"❌ Internal error: {str(e)}", exc_info=True)
        return JSONRPCResponse(
            id=None,
            error=JSONRPCError(code=MCPErrorCode.INTERNAL_ERROR, message=str(e)),
        ).model_dump()


@app.post("/api/chat")
async def chat_endpoint(
    chat: ChatMessage,
    current_user: User = Depends(get_current_user),
):
    """Send a chat message and get a streaming response.

    This endpoint:
    1. Requires authentication (JWT token via cookie or header)
    2. Accepts a user message
    3. Processes it with the LLM
    4. Automatically executes tools if needed
    5. Streams the response via SSE
    """
    message_preview = (
        chat.message[:50] + "..." if len(chat.message) > 50 else chat.message
    )
    logger.info("=" * 60)
    logger.info("💬 New Chat Request")
    logger.info(f"   User: {current_user.email} (ID: {current_user.id})")
    logger.info(f'   Message: "{message_preview}"')
    logger.info(
        f"   History length: {len(chat.conversation_history) if chat.conversation_history else 0} messages"
    )
    logger.info("=" * 60)

    async def generate():
        chunk_count = 0
        try:
            logger.info("📡 Starting response stream generation")
            async for chunk in mcp_server.process_chat_message(
                message=chat.message,
                conversation_history=chat.conversation_history,
                user_id=current_user.id,
            ):
                chunk_count += 1
                if chunk_count % 10 == 0:
                    logger.debug(f"   📦 Sent {chunk_count} chunks")
                yield chunk

            logger.info(f"✅ Stream complete. Total chunks sent: {chunk_count}")

        except Exception as e:
            logger.error(f"❌ Error during stream generation: {str(e)}", exc_info=True)
            yield f"\n\n[Error: {str(e)}]"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/tools")
async def list_tools():
    """List available MCP tools."""
    logger.debug("🔧 Tools list requested")
    tools = mcp_server.get_tools()
    logger.info(f"   Returning {len(tools)} available tools")
    return {"tools": [tool.model_dump() for tool in tools]}


@app.get("/api/approvals/pending")
async def get_pending_approvals():
    """Get all pending approval requests.

    Returns a list of approval requests that are waiting for user action.
    """
    logger.debug("🔔 Pending approvals requested")
    approval_store.cleanup()
    pending = approval_store.get_all_pending()

    logger.info(f"   Returning {len(pending)} pending approval(s)")

    return {
        "approvals": [
            {
                "request_id": req.request_id,
                "tool_name": req.tool_name,
                "tool_id": req.tool_id,
                "arguments": req.arguments,
                "tool_description": req.tool_description,
                "user_message": req.user_message,
                "created_at": req.created_at.isoformat(),
                "expires_at": req.expires_at.isoformat(),
                "status": req.status,
            }
            for req in pending
        ]
    }


@app.post("/api/approve")
async def handle_approval(decision: ApprovalDecision):
    """Handle user's approval decision for a pending tool execution.

    Args:
        decision: User's approval decision (request_id and approved boolean)

    Returns:
        Status of the approval action
    """
    logger.info(
        f"🔔 Approval decision received: {decision.request_id} -> {'APPROVE' if decision.approved else 'DENY'}"
    )

    approval_store.cleanup()

    if decision.approved:
        success = approval_store.approve_request(decision.request_id)
        if success:
            logger.info(f"   ✅ Request {decision.request_id} approved")
        else:
            logger.warning(f"   ❌ Could not approve request {decision.request_id}")
    else:
        success = approval_store.deny_request(decision.request_id)
        if success:
            logger.info(f"   ✅ Request {decision.request_id} denied")
        else:
            logger.warning(f"   ❌ Could not deny request {decision.request_id}")

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Approval request not found, expired, or already processed",
        )

    return {
        "status": "approved" if decision.approved else "denied",
        "request_id": decision.request_id,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.RELOAD,
    )
