"""Base tool interface for MCP tools."""
from abc import ABC, abstractmethod
from typing import Any, Dict
from pydantic import BaseModel, Field


class ToolSchema(BaseModel):
    """Tool schema definition."""
    type: str = "object"
    properties: Dict[str, Any] = Field(default_factory=dict)
    required: list[str] = Field(default_factory=list)


class BaseTool(ABC):
    """Abstract base class for MCP tools."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description."""
        pass

    @property
    @abstractmethod
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema for tool input parameters."""
        pass

    @property
    def requires_approval(self) -> bool:
        """Whether this tool requires human approval before execution.

        Default is False. Override this property in tools that need approval.
        """
        return False

    @abstractmethod
    async def execute(self, **kwargs: Any) -> dict[str, Any]:
        """Execute the tool.

        Args:
            **kwargs: Tool parameters

        Returns:
            Tool execution result
        """
        pass

    def to_dict(self) -> dict[str, Any]:
        """Convert tool to MCP tool format.

        Returns:
            Dictionary representation of the tool
        """
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "requiresApproval": self.requires_approval,
        }
