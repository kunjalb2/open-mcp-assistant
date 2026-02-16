"""Human-in-the-Loop (HITL) approval system for MCP tools.

This module provides a mechanism for tools that require human approval
before execution. Users can approve or deny tool executions through the API.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ApprovalRequest(BaseModel):
    """Represents a pending approval request.

    Attributes:
        request_id: Unique identifier for this approval request
        tool_name: Name of the tool being executed
        tool_id: ID of the tool call from LLM
        arguments: Arguments that will be passed to the tool
        user_message: Original user message that triggered this tool call
        tool_description: Description of what the tool does
        status: Current status (pending, approved, denied, expired, completed)
        created_at: When this request was created
        expires_at: When this request expires (default 5 minutes)
    """

    request_id: str
    tool_name: str
    tool_id: str
    arguments: Dict
    user_message: str
    tool_description: str
    status: str = "pending"
    created_at: datetime
    expires_at: datetime

    approved_at: Optional[datetime] = None
    denied_at: Optional[datetime] = None

    class Config:
        """Pydantic config for datetime serialization."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ApprovalStore:
    """In-memory store for approval requests.

    This class manages the lifecycle of approval requests:
    - Creating new requests
    - Tracking status changes
    - Cleaning up expired requests
    """

    def __init__(self):
        """Initialize the approval store."""
        self._approvals: Dict[str, ApprovalRequest] = {}
        self._default_timeout_minutes = 5

    def create_request(
        self,
        tool_id: str,
        tool_name: str,
        tool_description: str,
        arguments: Dict,
        user_message: str,
        timeout_minutes: Optional[int] = None,
    ) -> ApprovalRequest:
        """Create a new approval request.

        Args:
            tool_id: ID of the tool call from LLM
            tool_name: Name of the tool being executed
            tool_description: Description of what the tool does
            arguments: Arguments that will be passed to the tool
            user_message: Original user message that triggered this tool call
            timeout_minutes: Custom timeout in minutes (uses default if None)

        Returns:
            The created ApprovalRequest object
        """
        request_id = f"approval_{tool_id}_{int(datetime.now().timestamp())}"
        now = datetime.now()
        timeout = timeout_minutes or self._default_timeout_minutes

        request = ApprovalRequest(
            request_id=request_id,
            tool_id=tool_id,
            tool_name=tool_name,
            tool_description=tool_description,
            arguments=arguments,
            user_message=user_message,
            status="pending",
            created_at=now,
            expires_at=now + timedelta(minutes=timeout),
        )

        self._approvals[request_id] = request
        logger.info(f"Created approval request: {request_id} for tool: {tool_name}")

        return request

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get an approval request by ID.

        Args:
            request_id: The request ID to look up

        Returns:
            The ApprovalRequest if found, None otherwise
        """
        request = self._approvals.get(request_id)

        # Auto-expire if past expiration time
        if request and request.status == "pending" and request.expires_at < datetime.now():
            request.status = "expired"
            logger.warning(f"Approval request {request_id} has expired")

        return request

    def approve_request(self, request_id: str) -> bool:
        """Approve an approval request.

        Args:
            request_id: The request ID to approve

        Returns:
            True if the request was approved, False if not found or not in pending state
        """
        request = self.get_request(request_id)

        if not request:
            logger.warning(f"Cannot approve: request {request_id} not found")
            return False

        if request.status != "pending":
            logger.warning(f"Cannot approve: request {request_id} is not pending (status: {request.status})")
            return False

        request.status = "approved"
        request.approved_at = datetime.now()
        logger.info(f"Approved request: {request_id} for tool: {request.tool_name}")

        return True

    def deny_request(self, request_id: str) -> bool:
        """Deny an approval request.

        Args:
            request_id: The request ID to deny

        Returns:
            True if the request was denied, False if not found or not in pending state
        """
        request = self.get_request(request_id)

        if not request:
            logger.warning(f"Cannot deny: request {request_id} not found")
            return False

        if request.status != "pending":
            logger.warning(f"Cannot deny: request {request_id} is not pending (status: {request.status})")
            return False

        request.status = "denied"
        request.denied_at = datetime.now()
        logger.info(f"Denied request: {request_id} for tool: {request.tool_name}")

        return True

    def complete_request(self, request_id: str) -> bool:
        """Mark a request as completed after successful tool execution.

        Args:
            request_id: The request ID to mark as completed

        Returns:
            True if the request was marked completed, False if not found
        """
        request = self.get_request(request_id)

        if not request:
            return False

        request.status = "completed"
        logger.info(f"Completed request: {request_id} for tool: {request.tool_name}")

        return True

    def get_all_pending(self) -> List[ApprovalRequest]:
        """Get all pending approval requests.

        Returns:
            List of all pending approval requests that haven't expired
        """
        now = datetime.now()
        pending = []

        for request in self._approvals.values():
            # Check if still pending and not expired
            if request.status == "pending" and request.expires_at >= now:
                pending.append(request)
            elif request.status == "pending" and request.expires_at < now:
                # Mark as expired
                request.status = "expired"

        return pending

    def get_by_tool_call_id(self, tool_call_id: str) -> List[ApprovalRequest]:
        """Get all approval requests for a specific tool call ID.

        Args:
            tool_call_id: The tool call ID to look up

        Returns:
            List of approval requests for this tool call
        """
        matching = []

        for request in self._approvals.values():
            if request.tool_id == tool_call_id:
                matching.append(request)

        return matching

    def cleanup(self) -> int:
        """Remove expired and old requests from storage.

        Returns:
            Number of requests removed
        """
        now = datetime.now()
        expired = []

        # Find expired requests (expired more than 1 hour ago)
        cutoff = now - timedelta(hours=1)

        for request_id, request in list(self._approvals.items()):
            if request.expires_at < cutoff:
                expired.append(request_id)

        # Remove expired requests
        for request_id in expired:
            del self._approvals[request_id]

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired approval requests")

        return len(expired)

    def get_status_for_tool_call(self, tool_call_id: str) -> Optional[str]:
        """Get the approval status for a tool call.

        Args:
            tool_call_id: The tool call ID to check

        Returns:
            Status string if found, None otherwise
        """
        requests = self.get_by_tool_call_id(tool_call_id)

        if not requests:
            return None

        # Return the status of the first (should be only one) request
        return requests[0].status


# Singleton instance
approval_store = ApprovalStore()
