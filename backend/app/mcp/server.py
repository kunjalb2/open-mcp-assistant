"""MCP Server implementation with tool registration and execution."""
import json
import logging
import asyncio
from typing import Any, AsyncGenerator
from fastapi import HTTPException

from app.mcp.protocol import (
    JSONRPCRequest,
    JSONRPCResponse,
    JSONRPCError,
    MCPTool,
    MCPErrorCode,
)
from app.mcp.transport import SSETransport
from app.tools.base import BaseTool
from app.tools.weather import WeatherTool
from app.tools.loan_calculator import HomeLoanCalculatorTool
from app.tools.email_tool import SendEmailTool
from app.tools.joke_tool import JokeTool
from app.tools.flight_search_tool import FlightSearchTool
from app.tools.flight_booking_tool import FlightBookingTool
from app.llm.openrouter_client import llm_client

# Configure logger
logger = logging.getLogger(__name__)


class MCPServer:
    """MCP Server with tool management and request handling."""

    def __init__(self):
        """Initialize MCP server with available tools."""
        self._tools: dict[str, BaseTool] = {}
        self._register_default_tools()
        logger.info(f"🔧 MCP Server initialized with {len(self._tools)} tools")

    def _register_default_tools(self):
        """Register default tools."""
        logger.info("📦 Registering default tools...")
        self.register_tool(WeatherTool())
        self.register_tool(HomeLoanCalculatorTool())
        self.register_tool(SendEmailTool())
        self.register_tool(JokeTool())
        self.register_tool(FlightSearchTool())
        self.register_tool(FlightBookingTool())
        logger.info(f"   ✓ Registered {len(self._tools)} tools successfully")

    def register_tool(self, tool: BaseTool):
        """Register a tool with the server.

        Args:
            tool: Tool instance to register
        """
        self._tools[tool.name] = tool
        logger.debug(f"   ✓ Registered tool: {tool.name}")

    def get_tools(self) -> list[MCPTool]:
        """Get all registered tools.

        Returns:
            List of MCP tool definitions
        """
        return [
            MCPTool(
                name=tool.name,
                description=tool.description,
                inputSchema=tool.input_schema,
                requiresApproval=tool.requires_approval,
            )
            for tool in self._tools.values()
        ]

    async def execute_tool(self, name: str, arguments: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        """Execute a tool by name.

        Args:
            name: Tool name
            arguments: Tool arguments
            user_id: Optional user ID for authenticated requests

        Returns:
            Tool execution result

        Raises:
            HTTPException: If tool not found or execution fails
        """
        logger.info(f"🔧 Executing tool: {name}")
        logger.debug(f"   Arguments: {json.dumps(arguments, indent=2)}")

        tool = self._tools.get(name)
        if not tool:
            logger.error(f"   ❌ Tool '{name}' not found")
            raise HTTPException(status_code=404, detail=f"Tool '{name}' not found")

        try:
            logger.info(f"   ⚙️  Running {name}...")

            # Set user_id on FlightBookingTool if provided
            if user_id is not None and isinstance(tool, FlightBookingTool):
                tool.set_user_id(user_id)

            result = await tool.execute(**arguments)
            logger.info(f"   ✅ Tool executed successfully")
            logger.debug(f"   Result: {json.dumps(result, indent=2)}")
            return result
        except Exception as e:
            logger.error(f"   ❌ Tool execution failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Tool execution failed: {e}")

    async def handle_request(self, request: JSONRPCRequest) -> JSONRPCResponse:
        """Handle a JSON-RPC request.

        Args:
            request: JSON-RPC request

        Returns:
            JSON-RPC response
        """
        logger.debug(f"📨 Handling JSON-RPC request: {request.method}")

        try:
            if request.method == "tools/list":
                return self._handle_tools_list(request)
            elif request.method == "tools/call":
                return await self._handle_tools_call(request)
            elif request.method == "ping":
                return self._handle_ping(request)
            else:
                logger.warning(f"   ⚠️  Unknown method: {request.method}")
                return JSONRPCResponse(
                    id=request.id,
                    error=JSONRPCError(
                        code=MCPErrorCode.METHOD_NOT_FOUND,
                        message=f"Method not found: {request.method}"
                    )
                )
        except Exception as e:
            logger.error(f"   ❌ Error handling request: {str(e)}", exc_info=True)
            return JSONRPCResponse(
                id=request.id,
                error=JSONRPCError(
                    code=MCPErrorCode.INTERNAL_ERROR,
                    message=str(e)
                )
            )

    def _handle_tools_list(self, request: JSONRPCRequest) -> JSONRPCResponse:
        """Handle tools/list request.

        Args:
            request: JSON-RPC request

        Returns:
            JSON-RPC response with tools list
        """
        logger.debug("   📋 Processing tools/list request")
        tools = self.get_tools()
        result = {
            "tools": [tool.model_dump() for tool in tools]
        }
        logger.debug(f"   Returning {len(tools)} tools")
        return JSONRPCResponse(id=request.id, result=result)

    async def _handle_tools_call(self, request: JSONRPCRequest) -> JSONRPCResponse:
        """Handle tools/call request.

        Args:
            request: JSON-RPC request

        Returns:
            JSON-RPC response with tool result
        """
        logger.debug("   📞 Processing tools/call request")
        params = request.params or {}
        name = params.get("name")
        arguments = params.get("arguments", {})

        if not name:
            logger.warning("   ⚠️  Missing required parameter: name")
            return JSONRPCResponse(
                id=request.id,
                error=JSONRPCError(
                    code=MCPErrorCode.INVALID_PARAMS,
                    message="Missing required parameter: name"
                )
            )

        try:
            result = await self.execute_tool(name, arguments)
            return JSONRPCResponse(
                id=request.id,
                result={
                    "content": [{"type": "text", "text": json.dumps(result)}],
                    "isError": False
                }
            )
        except HTTPException as e:
            return JSONRPCResponse(
                id=request.id,
                error=JSONRPCError(
                    code=MCPErrorCode.INTERNAL_ERROR,
                    message=e.detail
                )
            )

    def _handle_ping(self, request: JSONRPCRequest) -> JSONRPCResponse:
        """Handle ping request.

        Args:
            request: JSON-RPC request

        Returns:
            JSON-RPC response with pong
        """
        logger.debug("   🏓 Processing ping request")
        return JSONRPCResponse(id=request.id, result={"status": "pong"})

    async def process_chat_message(
        self,
        message: str,
        conversation_history: list[dict[str, Any]] | None = None,
        user_id: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Process a chat message with LLM and tool support.

        Args:
            message: User message
            conversation_history: Optional conversation history
            user_id: Optional user ID for authenticated requests

        Yields:
            Response content chunks
        """
        logger.info("🤖 MCP Server: Processing chat message")
        if user_id:
            logger.debug(f"   User ID: {user_id}")
        logger.debug(f"   Message: {message[:100]}{'...' if len(message) > 100 else ''}")

        messages = conversation_history or []
        messages.append({"role": "user", "content": message})

        tools = self.get_tools()
        logger.info(f"   Available tools: {[t.name for t in tools]}")

        async def tool_executor(name: str, args: dict) -> dict:
            logger.info(f"   🔄 Tool executor called: {name}")
            return await self.execute_tool(name, args, user_id=user_id)

        logger.info("   📡 Sending to LLM client...")
        async for chunk in llm_client.chat_completion_with_tools(
            messages=messages,
            tools=tools,
            tool_executor=tool_executor,
        ):
            yield chunk

        logger.info("   ✅ Chat processing complete")


# Singleton instance
mcp_server = MCPServer()
