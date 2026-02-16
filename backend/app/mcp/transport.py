"""Streamable HTTP transport using SSE for MCP."""
import json
import asyncio
from typing import Any, AsyncGenerator, Optional
from fastapi import Request
from sse_starlette.sse import EventSourceResponse
from pydantic import ValidationError

from app.mcp.protocol import (
    JSONRPCRequest,
    JSONRPCResponse,
    JSONRPCError,
    MCPErrorCode,
)


class SSETransport:
    """SSE-based transport for MCP messages."""

    @staticmethod
    async def parse_request(request: Request) -> JSONRPCRequest:
        """Parse incoming HTTP request as JSON-RPC.

        Args:
            request: FastAPI request object

        Returns:
            Parsed JSONRPCRequest

        Raises:
            ValueError: If request is invalid
        """
        try:
            body = await request.json()
            return JSONRPCRequest(**body)
        except ValidationError as e:
            raise ValueError(f"Invalid JSON-RPC request: {e}")
        except Exception as e:
            raise ValueError(f"Failed to parse request: {e}")

    @staticmethod
    def format_response(
        request_id: Optional[str],
        result: Optional[Any] = None,
        error: Optional[JSONRPCError] = None,
    ) -> JSONRPCResponse:
        """Format a JSON-RPC response.

        Args:
            request_id: The request ID to respond to
            result: The result data (if successful)
            error: The error object (if failed)

        Returns:
            JSONRPCResponse object
        """
        return JSONRPCResponse(
            id=request_id,
            result=result,
            error=error,
        )

    @staticmethod
    def format_error(code: int, message: str, data: Any = None) -> JSONRPCError:
        """Format a JSON-RPC error.

        Args:
            code: Error code
            message: Error message
            data: Optional error data

        Returns:
            JSONRPCError object
        """
        return JSONRPCError(code=code, message=message, data=data)

    @staticmethod
    async def stream_response(
        request: Request,
        message_generator: AsyncGenerator[dict[str, Any], None],
    ) -> EventSourceResponse:
        """Stream responses via Server-Sent Events.

        Args:
            request: FastAPI request object
            message_generator: Async generator yielding message chunks

        Returns:
            EventSourceResponse for SSE streaming
        """
        async def event_generator():
            try:
                async for chunk in message_generator:
                    yield chunk
            except asyncio.CancelledError:
                # Client disconnected
                return
            except Exception as e:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": str(e)})
                }

        return EventSourceResponse(
            event_generator(),
            media_type="text/event-stream",
        )

    @staticmethod
    async def stream_chunks(
        chunks: AsyncGenerator[str, None],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Convert string chunks to SSE events.

        Args:
            chunks: Async generator of string chunks

        Yields:
            SSE event dictionaries
        """
        async for chunk in chunks:
            yield {
                "event": "message",
                "data": json.dumps({"content": chunk})
            }
