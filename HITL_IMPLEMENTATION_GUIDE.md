# Human-in-the-Loop (HITL) Implementation Guide

## Complete End-to-End Guide for HITL in MCP Chat Application

This guide provides a comprehensive walkthrough of implementing Human-in-the-Loop (HITL) approval workflow in the MCP Chat Application. HITL allows the AI system to pause and request human approval before executing sensitive operations.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Implementation Steps](#implementation-steps)
4. [Testing Guide](#testing-guide)
5. [Deployment Considerations](#deployment-considerations)
6. [Troubleshooting](#troubleshooting)

---

## Overview

### What is HITL?

Human-in-the-Loop (HITL) is a safety pattern where AI systems pause execution to request human approval before performing certain actions. This is critical for:

- **Sending emails/SMS** - Prevent accidental messages
- **Flight bookings** - Prevent unintended purchases
- **Database operations** - Prevent unintended data deletion
- **API calls** - Control costs from external services
- **File operations** - Review before modifying/deleting files
- **System changes** - Review configuration changes

### Before HITL

```
User: "Send email to john@example.com"
    ↓
AI: Immediately sends email ❌ (No control!)
```

### After HITL

```
User: "Send email to john@example.com"
    ↓
AI: "I'll send an email. Please approve."
    ↓
Popup appears: "Send email to john@example.com? [Approve] [Deny]"
    ↓
User: [Approve]
    ↓
AI: Sends email ✅ (With human control!)
```

---

## Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Chat Interface                                               │   │
│  │  • User sends message                                       │   │
│  │  • AI responds normally for safe tools                     │   │
│  │  • For sensitive tools: Approval popup appears             │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ HTTP POST /api/chat
                                │ (with streaming response)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         FASTAPI BACKEND                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Approval System (app/approval.py)                           │   │
│  │  • ApprovalRequest: Stores request details                 │   │
│  │  • ApprovalStore: In-memory storage with lifecycle mgmt     │   │
│  │  • Status transitions: pending → approved/denied/expired   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                │                                    │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Tool Execution with HITL Check                              │   │
│  │  1. LLM requests tool execution                            │   │
│  │  2. Check: tool.requires_approval?                         │   │
│  │  3. If YES: Create approval request                         │   │
│  │  4. Stream notification to frontend                         │   │
│  │  5. Wait for user decision (polling)                       │   │
│  │  6. Execute only if approved                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                │                                    │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ API Endpoints                                               │   │
│  │  • GET /api/approvals/pending - List pending requests     │   │
│  │  • POST /api/approve - Submit approval decision             │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ Polling (every 2s)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Approval Detection                                          │   │
│  │  • Detect marker in SSE stream: "🔔 Human Approval Required"│  │
│  │  • Start polling for pending approvals                       │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                │                                    │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ ApprovalPopup Component                                     │   │
│  │  • Modal overlay with tool details                         │   │
│  │  • Approve/Deny buttons for each request                   │   │
│  │  • Status indicators (approved/denied/error)              │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### Component Interaction Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                         HITL DATA FLOW                            │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  USER                                                             │
│    "Send email to john@example.com"                              │
│         │                                                         │
│         ▼                                                         │
│  FRONTEND: POST /api/chat                                         │
│    {message: "Send email to john@example.com"}                   │
│         │                                                         │
│         ▼                                                         │
│  BACKEND: LLM Client                                              │
│    • Send to OpenRouter with tools                                │
│    • OpenRouter returns: tool_calls=[{name: "send_email", ...}]  │
│         │                                                         │
│         ▼                                                         │
│  HITL CHECK                                                       │
│    • Does send_email require approval? YES                        │
│    • Create approval_request:                                    │
│      {                                                            │
│        request_id: "approval_call_abc_123",                      │
│        tool_name: "send_email",                                   │
│        arguments: {to: "john@example.com", ...},                  │
│        status: "pending"                                          │
│      }                                                            │
│    • Store in approval_store                                      │
│         │                                                         │
│         ▼                                                         │
│  STREAM TO FRONTEND                                               │
│    yield "🔔 Human Approval Required\n"                           │
│    yield "The following actions require approval:\n"              │
│    yield "**Send an email to a recipient**\n"                    │
│    yield "Arguments: {to: 'john@example.com', ...}\n"            │
│    yield "Approval ID: approval_call_abc_123\n"                   │
│         │                                                         │
│         ▼                                                         │
│  FRONTEND: Detection                                             │
│    • Detect "🔔 Human Approval Required" in stream                │
│    • Set approvalsNeeded = true                                   │
│    • Start polling: GET /api/approvals/pending                    │
│         │                                                         │
│         ▼                                                         │
│  POLLING LOOP (every 2 seconds)                                   │
│    GET /api/approvals/pending →                                  │
│    {                                                              │
│      approvals: [{                                               │
│        request_id: "approval_call_abc_123",                      │
│        tool_name: "send_email",                                   │
│        arguments: {to: "john@example.com", ...},                  │
│        tool_description: "Send an email to a recipient",          │
│        status: "pending"                                          │
│      }]                                                           │
│    }                                                              │
│         │                                                         │
│         ▼                                                         │
│  APPROVAL POPUP DISPLAYED                                         │
│    ┌────────────────────────────────────────────────────────┐   │
│    │  🔔 Approval Required                                     │   │
│    │                                                          │   │
│    │  Send an email to a recipient                             │   │
│    │  {                                                        │   │
│    │    "to": "john@example.com",                             │   │
│    │    "subject": "Test",                                    │   │
│    │    "body": "Hello"                                       │   │
│    │  }                                                        │   │
│    │                                                          │   │
│    │  ID: approval_call_abc_123                                │   │
│    │                                                          │   │
│    │  [✓ Approve]  [✗ Deny]                                   │   │
│    └────────────────────────────────────────────────────────┘   │
│         │                                                         │
│    USER CLICKS "APPROVE"                                         │
│         │                                                         │
│         ▼                                                         │
│  POST /api/approve                                              │
│    {                                                              │
│      request_id: "approval_call_abc_123",                        │
│      approved: true                                              │
│    }                                                              │
│         │                                                         │
│         ▼                                                         │
│  BACKEND: Approval Decision                                      │
│    • Find request in approval_store                              │
│    • Update status: "pending" → "approved"                       │
│    • Set approved_at = now                                       │
│         │                                                         │
│         ▼                                                         │
│  BACKEND: Resume Tool Execution                                  │
│    • Polling detects approved status                              │
│    • Execute SendEmailTool.execute(to="john@example.com", ...)    │
│    • Return result: {success: true, to: "john@example.com", ...}  │
│    • Send result to OpenRouter                                   │
│    • Stream final response to frontend                            │
│         │                                                         │
│         ▼                                                         │
│  FRONTEND: Display Response                                       │
│    "Email sent successfully to john@example.com"                  │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

---

## Implementation Steps

### Phase 1: Backend Foundation

#### Step 1.1: Create Approval System

Create `backend/app/approval.py`:

```python
"""Human-in-the-Loop (HITL) approval system for MCP tools."""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ApprovalRequest(BaseModel):
    """Represents a pending approval request."""
    request_id: str
    tool_name: str
    tool_id: str
    arguments: Dict
    user_message: str
    tool_description: str
    status: str = "pending"  # pending, approved, denied, expired, completed
    created_at: datetime
    expires_at: datetime
    approved_at: Optional[datetime] = None
    denied_at: Optional[datetime] = None


class ApprovalStore:
    """In-memory store for approval requests."""

    def __init__(self):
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
        """Create a new approval request."""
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
        """Get an approval request by ID."""
        request = self._approvals.get(request_id)
        if request and request.status == "pending" and request.expires_at < datetime.now():
            request.status = "expired"
        return request

    def approve_request(self, request_id: str) -> bool:
        """Approve an approval request."""
        request = self.get_request(request_id)
        if request and request.status == "pending":
            request.status = "approved"
            request.approved_at = datetime.now()
            logger.info(f"Approved request: {request_id}")
            return True
        return False

    def deny_request(self, request_id: str) -> bool:
        """Deny an approval request."""
        request = self.get_request(request_id)
        if request and request.status == "pending":
            request.status = "denied"
            request.denied_at = datetime.now()
            logger.info(f"Denied request: {request_id}")
            return True
        return False

    def complete_request(self, request_id: str) -> bool:
        """Mark a request as completed."""
        request = self.get_request(request_id)
        if request:
            request.status = "completed"
        return request is not None

    def get_all_pending(self) -> List[ApprovalRequest]:
        """Get all pending approval requests."""
        now = datetime.now()
        pending = []
        for request in self._approvals.values():
            if request.status == "pending" and request.expires_at >= now:
                pending.append(request)
            elif request.status == "pending" and request.expires_at < now:
                request.status = "expired"
        return pending

    def cleanup(self) -> int:
        """Remove expired requests (older than 1 hour)."""
        now = datetime.now()
        cutoff = now - timedelta(hours=1)
        expired = [
            rid for rid, req in self._approvals.items()
            if req.expires_at < cutoff
        ]
        for rid in expired:
            del self._approvals[rid]
        return len(expired)

    def get_status_for_tool_call(self, tool_call_id: str) -> Optional[str]:
        """Get the approval status for a tool call."""
        requests = [r for r in self._approvals.values() if r.tool_id == tool_call_id]
        return requests[0].status if requests else None


# Singleton instance
approval_store = ApprovalStore()
```

#### Step 1.2: Update Base Tool Interface

Update `backend/app/tools/base.py`:

```python
class BaseTool(ABC):
    # ... existing properties ...

    @property
    def requires_approval(self) -> bool:
        """Whether this tool requires human approval."""
        return False  # Default: no approval needed

    def to_dict(self) -> dict[str, Any]:
        """Convert tool to MCP tool format."""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "requiresApproval": self.requires_approval,  # Add this
        }
```

#### Step 1.3: Update MCP Protocol

Update `backend/app/mcp/protocol.py`:

```python
class MCPTool(BaseModel):
    """MCP tool definition."""
    name: str
    description: str
    inputSchema: dict[str, Any]
    requiresApproval: bool = Field(default=False)  # Add this
```

#### Step 1.4: Create Email Tool (Demo)

Create `backend/app/tools/email_tool.py`:

```python
"""Email tool for MCP chat application (requires approval)."""
from app.tools.base import BaseTool

class SendEmailTool(BaseTool):
    """Send email tool that requires human approval."""

    @property
    def name(self) -> str:
        return "send_email"

    @property
    def description(self) -> str:
        return "Send an email to a recipient. Requires human approval."

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Email recipient"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Email body"},
            },
            "required": ["to", "subject", "body"],
        }

    @property
    def requires_approval(self) -> bool:
        return True  # Requires approval

    async def execute(self, to: str, subject: str, body: str) -> dict:
        """Send an email (mock implementation)."""
        return {
            "success": True,
            "to": to,
            "subject": subject,
            "message": "Email sent successfully (mock)",
        }
```

**Note:** The codebase already includes `FlightBookingTool` (`app/tools/flight_booking_tool.py`) which is another example of a tool that requires approval. It demonstrates the HITL pattern for a flight booking scenario.

### Phase 2: LLM Client Integration

#### Step 2.1: Update LLM Client for HITL

Update `backend/app/llm/openrouter_client.py`:

Add imports:
```python
import json
import asyncio
from app.approval import approval_store
```

Update `chat_completion_with_tools()` method:

```python
async def chat_completion_with_tools(
    self,
    messages: list[dict[str, Any]],
    tools: list[MCPTool],
    tool_executor: callable,
) -> AsyncGenerator[str, None]:
    """Get chat completion with HITL support."""

    formatted_tools = self._format_tools(tools)

    # Step 1: Initial request
    response = await self.client.chat.completions.create(
        model=self.model,
        messages=messages,
        tools=formatted_tools if formatted_tools else None,
    )

    message = response.choices[0].message

    # Step 2: Check for tool calls
    if message.tool_calls:
        messages.append({
            "role": "assistant",
            "tool_calls": [tc.model_dump() for tc in message.tool_calls]
        })

        # NEW: HITL Check
        approval_requests = []
        tool_calls_to_execute = []

        for tool_call in message.tool_calls:
            tool = next((t for t in tools if t.name == tool_call.function.name), None)

            if tool and tool.requiresApproval:
                # Create approval request
                request = approval_store.create_request(
                    tool_id=tool_call.id,
                    tool_name=tool.name,
                    tool_description=tool.description,
                    arguments=json.loads(tool_call.function.arguments),
                    user_message=messages[-1]["content"]
                )
                approval_requests.append(request)
            else:
                # No approval needed
                tool_calls_to_execute.append(tool_call)

        # If approval needed, notify and wait
        if approval_requests:
            yield self._format_approval_request(approval_requests)
            await self._wait_for_approvals([r.request_id for r in approval_requests])

            # Check which were approved
            for request in approval_requests:
                status = approval_store.get_status_for_tool_call(request.tool_id)
                if status == "approved":
                    tool_call = next(
                        (tc for tc in message.tool_calls if tc.id == request.tool_id),
                        None
                    )
                    if tool_call:
                        tool_calls_to_execute.append(tool_call)
                elif status in ["denied", "expired"]:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": request.tool_id,
                        "content": json.dumps({
                            "error": f"Tool execution was {status}.",
                            status: True
                        })
                    })
                approval_store.complete_request(request.request_id)

        # Execute approved tools
        for tool_call in tool_calls_to_execute:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)

            try:
                result = await tool_executor(function_name, function_args)
                tool_result = json.dumps({"result": result})
            except Exception as e:
                tool_result = json.dumps({"error": str(e)})

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

        # Stream final response
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

Add helper methods:

```python
def _format_approval_request(self, requests: List) -> str:
    """Format approval requests for user display."""
    lines = ["\n\n🔔 **Human Approval Required**\n"]
    lines.append("The following actions require your approval:\n")

    for request in requests:
        lines.append(f"**{request.tool_description}**\n")
        lines.append("```json")
        lines.append(json.dumps(request.arguments, indent=2))
        lines.append("```\n")
        lines.append(f"**Approval ID:** `{request.request_id}`\n\n")

    return "\n".join(lines)

async def _wait_for_approvals(self, request_ids: List[str]) -> None:
    """Wait for all approval requests to be processed."""
    timeout = 300  # 5 minutes
    poll_interval = 2  # 2 seconds
    elapsed = 0

    while elapsed < timeout:
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval

        # Check if all processed
        all_processed = True
        for request_id in request_ids:
            request = approval_store.get_request(request_id)
            if request and request.status == "pending":
                all_processed = False
                break

        if all_processed:
            break
```

### Phase 3: API Endpoints

#### Step 3.1: Add Approval Endpoints

Update `backend/app/main.py`:

```python
from app.approval import approval_store

class ApprovalDecision(BaseModel):
    """User's approval decision."""
    request_id: str
    approved: bool

@app.get("/api/approvals/pending")
async def get_pending_approvals():
    """Get all pending approval requests."""
    approval_store.cleanup()
    pending = approval_store.get_all_pending()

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
    """Handle user's approval decision."""
    approval_store.cleanup()

    if decision.approved:
        success = approval_store.approve_request(decision.request_id)
    else:
        success = approval_store.deny_request(decision.request_id)

    if not success:
        raise HTTPException(status_code=404, detail="Request not found")

    return {
        "status": "approved" if decision.approved else "denied",
        "request_id": decision.request_id
    }
```

### Phase 4: Frontend Implementation

#### Step 4.1: Create Approvals API Client

Create `frontend/src/api/approvalsClient.js`:

```javascript
export class ApprovalsClient {
  constructor(baseUrl = '/api') {
    this.baseUrl = baseUrl;
  }

  async getPendingApprovals() {
    const response = await fetch(`${this.baseUrl}/approvals/pending`);
    if (!response.ok) {
      throw new Error(`Failed to fetch pending approvals: ${response.statusText}`);
    }
    return await response.json();
  }

  async sendApproval(approvalRequest) {
    const response = await fetch(`${this.baseUrl}/approve`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(approvalRequest),
    });
    if (!response.ok) {
      throw new Error(`Failed to send approval: ${response.statusText}`);
    }
    return await response.json();
  }

  async approve(requestId) {
    return this.sendApproval({request_id: requestId, approved: true});
  }

  async deny(requestId) {
    return this.sendApproval({request_id: requestId, approved: false});
  }
}

export const approvalsClient = new ApprovalsClient();
```

#### Step 4.2: Create Approval Popup Component

Create `frontend/src/components/ApprovalPopup.jsx`:

```jsx
import { useState } from 'react';
import { approvalsClient } from '../api/approvalsClient';

export function ApprovalPopup({ approvals, onComplete }) {
  const [processing, setProcessing] = useState({});
  const [results, setResults] = useState({});

  const handleApproval = async (requestId, approved) => {
    setProcessing(prev => ({...prev, [requestId]: true}));
    try {
      await approvalsClient.sendApproval({
        request_id: requestId,
        approved: approved
      });
      setResults(prev => ({...prev, [requestId]: approved ? 'approved' : 'denied'}));

      // Check if all processed
      const allProcessed = approvals.every(
        a => results[a.request_id] || a.request_id === requestId
      );
      if (allProcessed && onComplete) {
        setTimeout(() => onComplete(), 1000);
      }
    } finally {
      setProcessing(prev => ({...prev, [requestId]: false}));
    }
  };

  if (!approvals || approvals.length === 0) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />
      <div className="relative bg-white dark:bg-gray-800 rounded-2xl shadow-2xl p-6 max-w-2xl">
        <h2 className="text-xl font-bold mb-4">🔔 Approval Required</h2>
        <p className="text-gray-600 dark:text-gray-400 mb-4">
          The AI wants to perform these actions:
        </p>
        <div className="space-y-4">
          {approvals.map((approval) => {
            const result = results[approval.request_id];
            return (
              <div key={approval.request_id} className="p-4 border rounded-lg">
                <h3 className="font-semibold">{approval.tool_description}</h3>
                <pre className="text-xs bg-gray-100 dark:bg-gray-800 p-2 rounded">
                  {JSON.stringify(approval.arguments, null, 2)}
                </pre>
                <p className="text-xs text-gray-500 mt-2">
                  ID: {approval.request_id}
                </p>
                {result === 'approved' && (
                  <span className="text-green-600">✓ Approved</span>
                )}
                {result === 'denied' && (
                  <span className="text-red-600">✗ Denied</span>
                )}
                {!result && (
                  <div className="flex gap-2 mt-2">
                    <button
                      onClick={() => handleApproval(approval.request_id, true)}
                      disabled={processing[approval.request_id]}
                      className="px-3 py-1 bg-green-500 text-white rounded"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => handleApproval(approval.request_id, false)}
                      disabled={processing[approval.request_id]}
                      className="px-3 py-1 bg-red-500 text-white rounded"
                    >
                      Deny
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
```

#### Step 4.3: Update Chat Hook

Update `frontend/src/hooks/useMCPServer.js`:

```javascript
import { approvalsClient } from '../api/approvalsClient';

export function useMCPServer() {
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [approvalsNeeded, setApprovalsNeeded] = useState(false);
  const approvalCheckIntervalRef = useRef(null);

  const sendMessage = useCallback(async (userMessage) => {
    // ... existing code ...
    setPendingApprovals([]);
    setApprovalsNeeded(false);

    await mcpClient.sendMessage(
      userMessage,
      conversationHistory,
      (chunk) => {
        fullResponse += chunk;
        setCurrentStreamingContent(fullResponse);

        // Detect approval requests
        if (fullResponse.includes('🔔 **Human Approval Required**')) {
          setApprovalsNeeded(true);
          startApprovalCheck();
        }
      }
    );
  }, [messages, isStreaming]);

  const startApprovalCheck = useCallback(() => {
    stopApprovalCheck();
    checkPendingApprovals();
    approvalCheckIntervalRef.current = setInterval(checkPendingApprovals, 2000);
  }, []);

  const stopApprovalCheck = useCallback(() => {
    if (approvalCheckIntervalRef.current) {
      clearInterval(approvalCheckIntervalRef.current);
      approvalCheckIntervalRef.current = null;
    }
  }, []);

  const checkPendingApprovals = useCallback(async () => {
    try {
      const data = await approvalsClient.getPendingApprovals();
      if (data.approvals?.length > 0) {
        setPendingApprovals(data.approvals);
      }
    } catch (err) {
      console.error('Error checking approvals:', err);
    }
  }, []);

  const handleApprovalComplete = useCallback(() => {
    setPendingApprovals([]);
    setApprovalsNeeded(false);
    stopApprovalCheck();
  }, [stopApprovalCheck]);

  // Cleanup
  useEffect(() => {
    return () => stopApprovalCheck();
  }, [stopApprovalCheck]);

  return {
    // ... existing returns ...
    pendingApprovals,
    approvalsNeeded,
    handleApprovalComplete,
  };
}
```

#### Step 4.4: Update App Component

Update `frontend/src/App.jsx`:

```jsx
import { ApprovalPopup } from './components/ApprovalPopup';

export default function App() {
  const {
    // ... existing destructuring ...
    pendingApprovals,
    approvalsNeeded,
    handleApprovalComplete,
  } = useMCPServer();

  return (
    <div>
      {/* ... existing JSX ... */}

      {approvalsNeeded && pendingApprovals.length > 0 && (
        <ApprovalPopup
          approvals={pendingApprovals}
          onComplete={handleApprovalComplete}
        />
      )}
    </div>
  );
}
```

#### Step 4.5: Add Animations

Update `frontend/tailwind.config.js`:

```javascript
animation: {
  // ... existing animations ...
  'fade-in': 'fadeIn 0.2s ease-out',
  'slide-up': 'slideUp 0.3s ease-out',
},
keyframes: {
  // ... existing keyframes ...
  fadeIn: {
    'from': {opacity: '0'},
    'to': {opacity: '1'},
  },
  slideUp: {
    'from': {opacity: '0', transform: 'translateY(20px) scale(0.95)'},
    'to': {opacity: '1', transform: 'translateY(0) scale(1)'},
  },
},
```

---

## Testing Guide

### Manual Testing Steps

1. **Start Backend**
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

2. **Start Frontend**
```bash
cd frontend
npm run dev
```

3. **Open Browser**
Navigate to `http://localhost:5173`

### Test Cases

#### Test 1: Approval Flow

**Option A - Email Tool:**
1. Send message: "Send email to john@example.com with subject 'Test' and body 'Hello'"
2. Expected: Approval popup appears
3. Verify popup shows:
   - Tool description
   - Email arguments (to, subject, body)
   - Approval ID
   - Approve/Deny buttons
4. Click "Approve"
5. Verify: Email sent (mock), response continues

**Option B - Flight Booking Tool (Pre-built):**
1. Send message: "Search flights from Mumbai to Delhi tomorrow"
2. Wait for flight results
3. Send message: "Book the first flight AI-302"
4. Expected: Approval popup appears with flight details
5. Verify popup shows:
   - Flight ID, airline, route
   - Departure/arrival times
   - Approve/Deny buttons
6. Click "Approve"
7. Verify: Booking confirmed with PNR

#### Test 2: Denial Flow

1. Send message: "Send email to jane@example.com"
   OR
1. Send message: "Book flight 6E-2341" (after searching flights)
2. Click "Deny"
3. Verify: Tool not executed, error response

#### Test 3: Multiple Approvals

1. Create a second tool requiring approval
2. Send message that triggers both tools
3. Verify: Both requests shown in popup
4. Approve one, deny other
5. Verify: Only approved tool executes

#### Test 4: Timeout

1. Send approval request
2. Wait 5 minutes without responding
3. Verify: Request expires, error returned

### API Testing

#### Test Pending Approvals

```bash
curl http://localhost:8000/api/approvals/pending
```

#### Test Approval

```bash
curl -X POST http://localhost:8000/api/approve \
  -H "Content-Type: application/json" \
  -d '{"request_id": "approval_xxx", "approved": true}'
```

---

## Deployment Considerations

### Production Readiness

| Feature | Current | Production Recommendation |
|---------|---------|--------------------------|
| **Storage** | In-memory | PostgreSQL/Redis for persistence |
| **Scalability** | Single server | Distributed lock manager |
| **Authentication** | None | Add user authentication |
| **Rate Limiting** | None | Add rate limiting on approvals |
| **Audit Trail** | Logs only | Database audit table |
| **Notifications** | Polling | WebSocket for real-time |

### Security Considerations

1. **Validate approval IDs** - Prevent manipulation
2. **Rate limit** - Prevent spam
3. **Authentication** - Know who's approving
4. **HTTPS** - Required in production
5. **Sanitize arguments** - Before displaying in UI
6. **Timeout** - Always set expiration

---

## Troubleshooting

### Issue: Popup not appearing

**Check:**
- Frontend console for errors
- Network tab for failed requests
- SSE stream contains approval marker

**Solution:**
- Verify approval_client.js path
- Check CORS settings
- Ensure backend is streaming approval message

### Issue: Approval not executing tool

**Check:**
- Backend logs for approval status
- approval_store state
- Tool execution logic

**Solution:**
- Verify tool is in tool_calls_to_execute list
- Check approval status is "approved"
- Ensure tool_executor is called correctly

### Issue: Multiple approvals not working

**Check:**
- All requests have unique IDs
- Frontend polling retrieves all requests
- Popup renders list correctly

**Solution:**
- Verify approval_store.create_request() generates unique IDs
- Check get_all_pending() returns all requests
- Ensure popup maps over all approvals

---

## Summary

The HITL implementation provides:

✅ **Safety** - Human oversight for sensitive operations
✅ **Transparency** - Clear visibility into AI decisions
✅ **Control** - Approve/deny any tool execution
✅ **User Experience** - Smooth approval/denial interface
✅ **Extensibility** - Easy to add new approval-required tools

This pattern is essential for any AI system that can affect real-world systems!
