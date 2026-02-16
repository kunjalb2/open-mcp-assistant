"""JSON-RPC 2.0 protocol implementation for MCP."""
from typing import Any, Optional, TypeVar
from pydantic import BaseModel, Field
from enum import Enum


class JSONRPCVersion(str, Enum):
    """JSON-RPC version."""
    V2_0 = "2.0"


class JSONRPCError(BaseModel):
    """JSON-RPC error object."""
    code: int
    message: str
    data: Optional[Any] = None


class JSONRPCRequest(BaseModel):
    """JSON-RPC request object."""
    jsonrpc: JSONRPCVersion = Field(default=JSONRPCVersion.V2_0)
    id: Optional[str] = None
    method: str
    params: Optional[dict[str, Any]] = None


class JSONRPCResponse(BaseModel):
    """JSON-RPC response object."""
    jsonrpc: JSONRPCVersion = Field(default=JSONRPCVersion.V2_0)
    id: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[JSONRPCError] = None


class JSONRPCNotification(BaseModel):
    """JSON-RPC notification (no id)."""
    jsonrpc: JSONRPCVersion = Field(default=JSONRPCVersion.V2_0)
    method: str
    params: Optional[dict[str, Any]] = None


# MCP-specific models
class MCPTool(BaseModel):
    """MCP tool definition."""
    name: str
    description: str
    inputSchema: dict[str, Any]
    requiresApproval: bool = Field(default=False)


class MCPToolCall(BaseModel):
    """MCP tool call request."""
    name: str
    arguments: dict[str, Any]


class MCPToolResult(BaseModel):
    """MCP tool result."""
    content: list[dict[str, Any]]
    isError: bool = False


# Standard MCP error codes
class MCPErrorCode(int, Enum):
    """MCP error codes."""
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
