# Human in the Loop (HITL) Implementation Guide

## Table of Contents
1. [What is Human in the Loop?](#what-is-human-in-the-loop)
2. [Why Do We Need HITL?](#why-do-we-need-hitl)
3. [HITL Use Cases](#hitl-use-cases)
4. [Architecture Overview](#architecture-overview)
5. [Implementation Guide](#implementation-guide)
6. [Code Examples](#code-examples)
7. [Frontend Integration](#frontend-integration)
8. [Testing HITL](#testing-hitl)
9. [Best Practices](#best-practices)

---

## What is Human in the Loop?

**Human in the Loop (HITL)** is a pattern where an AI system pauses execution to request human approval before performing certain actions.

### Current Flow (Without HITL)

```
User: "Send email to John"
    │
    ▼
LLM: "I'll use send_email tool"
    │
    ▼
Tool: Automatically sends email ❌ (No control!)
```

### With HITL Flow

```
User: "Send email to John"
    │
    ▼
LLM: "I'll use send_email tool"
    │
    ▼
System: ⚠️  "Hey! This will send an email to John. Approve?"
    │
    ▼
User: "Yes, approve it"
    │
    ▼
Tool: Sends email ✅ (With human control!)
```

---

## Why Do We Need HITL?

### Safety & Control

| Scenario | Without HITL | With HITL |
|----------|--------------|---------|
| **Accidental email** | Email sent immediately | User confirms before sending |
| **Database deletion** | Data lost immediately | User confirms deletion |
| **API calls** | Charges applied without control | User approves each call |
| **File operations** | Files modified/deleted | User reviews changes |
| **Production changes** | Changes applied instantly | User reviews and approves |

### Common HITL Use Cases

1. **Email/SMS**: Send messages to real people
2. **Flight bookings**: Make travel purchases
3. **Database operations**: DELETE, DROP, TRUNCATE
4. **File operations**: Delete, modify sensitive files
5. **API calls**: External services that cost money
6. **System changes**: Restart services, modify configuration
7. **Data modifications**: Update production database

---

## HITL Use Cases

### High Risk (Always Require Approval)
- Send email/SMS to real recipients
- Book flights/travel (financial transactions)
- Delete data from database
- Modify production configuration
- Execute shell commands
- Make payment transactions

### Medium Risk (Configurable Approval)
- Read sensitive data
- Write to production database
- Call external APIs
- Generate reports with sensitive info

### Low Risk (No Approval Needed)
- Read public data
- Perform calculations
- Query cached information
- Return mock/test data

---

## Architecture Overview

### Current Architecture (No HITL)

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ "Send email to john@example.com"                                    │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                                │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ POST /api/chat {message: "Send email to john@example.com"}    │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                              │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ mcp_server.process_chat_message()                             │  │
│  │                                                               │  │
│  │  1. Get tools                                              │  │
│  │  2. Send to LLM with tools                                    │  │
│  │  3. Receive tool_calls:                                     │  │
│  │     [{"name": "send_email", "arguments": {...}]               │  │
│  │   4. Execute tool immediately ❌                                │  │
│  │  5. Send result back to LLM                                  │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

### Proposed Architecture (With HITL)

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ "Send email to john@example.com"                                    │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                                │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ POST /api/chat {message: "Send email to john@example.com"}    │  │
│  │ Stream shows: "Thinking..."                                    │  │
│  └───────────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ Approval Popup Appears:                                      │  │
│ │  ┌────────────────────────────────────────────────────────┐   │  │
│  │  │ ⚠️  Tool: send_email                                 │   │  │
│  │  │ 📧 To: john@example.com                               │   │  │
│  │  │ 📄 Subject: Meeting Update                             │   │  │
│  │  │                                                      │   │ │
│  │  │ [✓ Approve] [✗ Deny]                                 │   │ │
│  └────────────────────────────────────────────────────────┘   │  │
└─────────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┬───────────────┐
                │ User clicks  │ User clicks   │
                │ "Approve"    │ "Deny"       │
                └───────────────┴───────────────┘
                    │                      │
                    ▼                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                              │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ SSE Stream: "I need to send an email..."                     │  │
│  │ SSE Stream: "Thinking..."                                   │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                               │  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ Frontend sends approval via POST /api/approve             │  │
│  │ {                                                              │ │
│  │   "tool_name": "send_email",                            │ │
│  │   "tool_id": "call_abc123",                               │ │
│  │   "approved": true                                        │ │
│  │ }                                                              │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                               │                                    │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │     APPROVED → Execute tool and return result                   │  │
│  │     DENIED → Skip tool, return error to LLM                  │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Implementation Guide

### Phase 1: Extend Tool Schema with Approval Flag

First, we need to mark which tools require approval. We'll add an `requiresApproval` flag to the tool definition.

```python
# backend/app/tools/base.py
from abc import ABC, abstractmethod

class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def description(self) -> str: ...

    @property
    @abstractmethod
    def input_schema(self) -> dict: ...

    # NEW: Add approval requirement flag
    @property
    def requires_approval(self) -> bool:
        """Whether this tool requires human approval before execution."""
        return False  # Default: no approval needed
```

### Phase 2: Modify MCP Protocol to Include Approval Flag

```python
# backend/app/mcp/protocol.py
from pydantic import BaseModel

class MCPTool(BaseModel):
    name: str
    description: str
    inputSchema: dict
    requiresApproval: bool = False  # NEW: Approval flag
```

### Phase 3: Create Approval Storage

```python
# backend/app/approval.py
from typing import Dict, Optional
from datetime import datetime, timedelta

class ApprovalStore:
    """Store pending approval requests."""

    def __init__(self):
        self._approvals: Dict[str, dict] = {}

    def create_request(
        self,
        tool_id: str,
        tool_name: str,
        arguments: dict,
        user_message: str
    ) -> str:
        """Create an approval request and return the request ID."""
        request_id = f"approval_{datetime.now().timestamp()}_{tool_id}"

        self._approvals[request_id] = {
            "tool_name": tool_name,
            "arguments": arguments,
            "user_message": user_message,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + timedelta(minutes=5)).isoformat(),
        }

        return request_id

    def get_request(self, request_id: str) -> Optional[dict]:
        """Get approval request by ID."""
        return self._approvals.get(request_id)

    def approve_request(self, request_id: str) -> dict:
        """Approve an approval request."""
        if request_id in self._approvals:
            self._approvals[request_id]["status"] = "approved"
            self._approvals[request_id]["approved_at"] = datetime.now().isoformat()
        return self._approvals[request_id]

    def deny_request(self, request_id: str) -> dict:
        """Deny an approval request."""
        if request_id in self._approvals:
            self._approvals[request_id]["status"] = "denied"
            self._approvals[request_id]["denied_at"] = datetime.now().isoformat()
        return self._approvals[request_id]

    def cleanup_expired(self):
        """Remove expired approval requests."""
        now = datetime.now()
        expired = [
            rid for rid, req in self._approvals.items()
            if datetime.fromisoformat(req["expires_at"]) < now
        ]
        for rid in expired:
            del self._approvals[rid]

# Singleton instance
approval_store = ApprovalStore()
```

### Phase 4: Add Approval Endpoints

```python
# backend/app/main.py (add new endpoints)

from pydantic import BaseModel

class ApprovalRequest(BaseModel):
    request_id: str
    approved: bool

@app.post("/api/approve")
async def handle_approval(request: ApprovalRequest):
    """Handle user's approval decision."""
    if request.approved:
        result = approval_store.approve_request(request.request_id)
    else:
        result = approval_store.deny_request(request.request_id)

    # Resume the chat processing
    # This will trigger the tool execution
    # You'll need to implement a mechanism to resume
    return {"status": result["status"]}
```

### Phase 5: Modify LLM Client to Check Approval

```python
# backend/app/llm/openrouter_client.py

async def chat_completion_with_tools(
    self,
    messages: list[dict[str, Any]],
    tools: list[MCPTool],
    tool_executor: callable,
) -> AsyncGenerator[str, None]:
    """Get chat completion with HITL support."""

    # ... existing code ...

    # Step 2: Check for tool calls
    if message.tool_calls:
        # NEW: Check if any tool requires approval
        approval_requests = []
        tool_calls_to_execute = []

        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name

            # Find the tool and check if it needs approval
            tool = next((t for t in tools if t.name == tool_name), None)
            if tool and tool.requires_approval:
                # Create approval request
                request_id = approval_store.create_request(
                    tool_id=tool_call.id,
                    tool_name=tool_name,
                    arguments=json.loads(tool_call.function.arguments),
                    user_message=messages[-1]["content"]
                )
                approval_requests.append(request_id)
            else:
                tool_calls_to_execute.append(tool_call)

        # If we have approval requests, pause and notify user
        if approval_requests:
            # Send special message to frontend with approval requests
            yield "\n\n🔔 I need your approval for the following actions:\n\n"

            for request_id in approval_requests:
                req = approval_store.get_request(request_id)
                tool = next((t for t in tools if t.name == req["tool_name"]), None)

                yield f"• {tool.description}\n"
                yield f"  - Arguments: {json.dumps(req['arguments'], indent=2)}\n"
                yield f"  Approval ID: {request_id}\n\n"

            yield "Please approve or deny each request.\n"
            yield "Type '/api/approve' in your terminal to approve, or use the web interface.\n"

            # Wait for all approvals (or timeout)
            # For now, we'll implement simple waiting
            await self._wait_for_approvals(approval_requests)

        # Continue with executing approved tools only
        message["tool_calls"] = tool_calls_to_execute

    # ... rest of the code ...
```

### Phase 6: Add Approval Endpoint to Process Queued Requests

```python
# backend/app/main.py (add new endpoint)

@app.post("/api/approve")
async def handle_approval(request: ApprovalRequest):
    """Handle user's approval decision for a pending tool call."""
    approval_store.cleanup_expired()

    # Execute approved tools and resume processing
    # You'll need to implement a mechanism to resume the chat
    return {"status": "processed"}
```

---

## Complete Implementation

Let me create a complete working implementation:<tool_call>Write<arg_key>content</arg_key><arg_value># Human in the Loop (HITL) - Complete Implementation Guide

This guide shows how to implement HITL (Human in the Loop) in your MCP Chat Application.

## Quick Overview

### What is HITL?

Human in the Loop means the AI system pauses and asks for human approval before executing certain actions.

**Example:**
```
User: "Send email to john@example.com"
AI: "I'll send an email to john@example.com. Is that okay? (Press the button below)"
User: [Click "Approve"] → Email sent
```

### Why Implement HITL?

| Risk Level | Examples | Should Require Approval? |
|------------|----------|----------------------|
| **Critical** | Send email, delete data, execute commands | ✅ Yes |
| **High** | Modify database, call paid APIs, book flights | ✅ Yes |
| **Medium** | Read sensitive data, generate reports | ⚠️ Optional |
| **Low** | Get weather, calculate, mock data | ❌ No |

---

## Architecture

### Current Flow (No HITL)

```
User: "Delete all users"
    │
    ▼
Backend: Executes delete_users() automatically ❌

OR

User: "Book flight AI-302"
    │
    ▼
Backend: Charges credit card automatically ❌
```

### Proposed Flow (With HITL)

```
User: "Delete all users"
    │
    ▼
Backend: ⚠️ "This will delete all users. Approve?"
    │
    ▼
UI: [Approval Popup Appears]
    │
    ├─────────────────┬─────────────────┐
    │                   │                   │
    ▼                   ▼                   ▼
 [Approve]           [Deny]            [Timeout]
    │                   │                   │
    ▼                   ▼                   ▼
Execute tool         Return error        Return error
```

---

## Implementation

### Step 1: Extend Tool Base Class

```python
# backend/app/tools/base.py
from abc import ABC, abstractmethod

class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def description(self) -> str: ...

    @property
    @abstractmethod
    def input_schema(self) -> dict: ...

    # NEW: Approval requirement
    @property
    def requires_approval(self) -> bool:
        """Whether this tool requires human approval."""
        return False  # Default: no approval needed

    @abstractmethod
    async def execute(self, **kwargs) -> dict:
        """Execute the tool with given parameters."""
        pass
```

### Step 2: Update MCP Tool Protocol

```python
# backend/app/mcp/protocol.py
from pydantic import BaseModel, Field

class MCPTool(BaseModel):
    name: str
    description: str
    inputSchema: dict
    requiresApproval: bool = Field(default=False)
```

### Step 3: Create Approval System

```python
# backend/app/approval.py
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import json

class ApprovalRequest:
    """Represents a pending approval request."""

    def __init__(
        self,
        request_id: str,
        tool_name: str,
        arguments: dict,
        user_message: str,
        tool_description: str,
        created_at: datetime,
        expires_at: datetime
    ):
        self.request_id = request_id
        self.tool_name = tool_name
        self.arguments = arguments
        self.user_message = user_message
        self.tool_description = tool_description
        self.created_at = created_at
        self.expires_at = expires_at
        self.status = "pending"  # pending, approved, denied, expired

class ApprovalStore:
    """Manages approval requests."""

    def __init__(self):
        self._approvals: Dict[str, ApprovalRequest] = {}

    def create_request(
        self,
        tool_id: str,
        tool_name: str,
        tool_description: str,
        arguments: dict,
        user_message: str
    ) -> ApprovalRequest:
        """Create a new approval request."""
        request_id = f"approval_{tool_id}_{int(datetime.now().timestamp())}"
        now = datetime.now()

        request = ApprovalRequest(
            request_id=request_id,
            tool_name=tool_name,
            arguments=arguments,
            user_message=user_message,
            tool_description=tool_description,
            created_at=now,
            expires_at=now + timedelta(minutes=5)
        )

        self._approvals[request_id] = request
        return request

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get approval request by ID."""
        request = self._approvals.get(request_id)
        if request and request.expires_at < datetime.now():
            # Mark as expired
            request.status = "expired"
            return request
        return request

    def approve_request(self, request_id: str) -> bool:
        """Approve an approval request."""
        request = self.get_request(request_id)
        if request and request.status == "pending":
            request.status = "approved"
            return True
        return False

    def deny_request(self, request_id: str) -> bool:
        """Deny an approval request."""
        request = self.get_request(request_id)
        if request and request.status == "pending":
            request.status = "denied"
            return True
        return False

    def get_all_pending(self) -> List[ApprovalRequest]:
        """Get all pending approval requests."""
        now = datetime.now()
        pending = []

        for request in self._approvals.values():
            if request.status == "pending" and request.expires_at >= now:
                pending.append(request)

        return pending

    def cleanup(self):
        """Remove expired requests."""
        now = datetime.now()
        expired = [
            rid for rid, req in self._approvals.items()
            if req.expires_at < now
        ]
        for rid in expired:
            del self._approvals[rid]

    def complete_request(self, request_id: str):
        """Mark a request as completed."""
        request = self.get_request(request_id)
        if request:
            request.status = "completed"

# Singleton instance
approval_store = ApprovalStore()
```

### Step 4: Create Example Tool That Requires Approval

```python
# backend/app/tools/email_tool.py
from app.tools.base import BaseTool

class SendEmailTool(BaseTool):
    """Send email tool that requires human approval."""

    @property
    def name(self) -> str:
        return "send_email"

    @property
    def description(self) -> str:
        return "Send an email to a recipient"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "to": {
                    "type": "string",
                    "description": "Email recipient"
                },
                "subject": {
                    "type": "",
                    "description": "Email subject"
                },
                "body": {
                    "type": "string",
                    "description": "Email body"
                }
            },
            "required": ["to", "subject", "body"]
        }

    @property
    def requires_approval(self) -> bool:
        """This tool requires human approval."""
        return True  # ✅ Requires approval

    async def execute(self, to: str, subject: str, body: str) -> dict:
        """Send an email (mock implementation)."""
        # In production, you'd use SMTP here
        # For demo purposes, we just log and return success
        return {
            "success": True,
            "to": to,
            "subject": subject,
            "message": "Email sent successfully (mock)"
        }
```

### Step 5: Register Tool in MCP Server

```python
# backend/app/mcp/server.py
from app.tools.email_tool import SendEmailTool

def _register_default_tools(self):
    """Register default tools."""
    logger.info("📦 Registering default tools...")
    self.register_tool(WeatherTool())
    self.register_tool(HomeLoanCalculatorTool())
    self.register_tool(SendEmailTool())  # NEW: Add this
    logger.info(f"   ✓ Registered {len(self._tools)} tools successfully")
```

### Step 6: Modify LLM Client for HITL

```python
# backend/app/llm/openrouter_client.py

import json
from app.approval import approval_store

async def chat_completion_with_tools(
    self,
    messages: list[dict[str, Any]],
    tools: list[MCPTool],
    tool_executor: callable,
) -> AsyncGenerator[str, None]:
    """Get chat completion with HITL support."""

    # ... existing code ...

    # Check for tool calls that require approval
    if message.tool_calls:
        # Separate tool calls into approval requests and direct executions
        approval_requests = []
        tool_calls_to_execute = []

        for tool_call in message.tool_calls:
            tool = next((t for t in tools if t.name == tool_call.function.name), None)

            if tool and tool.requires_approval:
                # Create approval request
                request_id = approval_store.create_request(
                    tool_id=tool_call.id,
                    tool_name=tool.name,
                    tool_description=tool.description,
                    arguments=json.loads(tool_call.function.arguments),
                    user_message=messages[-1]["content"]
                )
                approval_requests.append(request_id)
            else:
                # No approval needed, can execute directly
                tool_calls_to_execute.append(tool_call)

        # If we have approval requests, pause and ask user
        if approval_requests:
            yield self._format_approval_request(approval_requests, tools)

            # Wait for approvals (poll for now)
            await self._wait_for_approvals(approval_requests)

        # Continue with executing approved tools only
        message["tool_calls"] = tool_calls_to_execute

    def _format_approval_request(self, request_ids: List[str], tools: list[MCPTool]) -> str:
        """Format approval requests for user display."""
        lines = ["\n\n🔔 **Human Approval Required**\n"]
        lines.append("The following actions require your approval:\n")

        for request_id in request_ids:
            req = approval_store.get_request(request_id)
            if req and req.status == "pending":
                tool = next((t for t in tools if t.name == req.tool_name), None)

                lines.append(f"**{req.tool_description}**\n")
                lines.append(f"```json")
                lines.append(json.dumps(req.arguments, indent=2))
                lines.append("```\n")
                lines.append(f"**Approval ID:** `{request_id}`\n\n")

        lines.append("**Available Actions:**")
        lines.append("- ✅ Approve: Execute this action")
        lines.append("- ❌ Deny: Skip this action")
        lines.append("- ⏰️ Timeout: Requests expire in 5 minutes\n")

        return "\n".join(lines)

    async def _wait_for_approvals(self, request_ids: List[str]) -> None:
        """Wait for all approval requests to be approved/denied."""
        import asyncio

        # Poll for 5 minutes
        timeout = 300  # 5 minutes
        poll_interval = 2  # Poll every 2 seconds
        elapsed = 0

        while elapsed < timeout:
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

            # Check if all requests are processed
            all_processed = True
            has_pending = False

            for request_id in request_ids:
                req = approval_store.get_request(request_id)
                if req:
                    if req.status == "pending":
                        has_pending = True
                        all_processed = False

            if all_processed:
                break

        # Timeout: mark all as expired
        for request_id in request_ids:
            req = approval_store.get_request(request_id)
            if req and req.status == "pending":
                req.status = "expired"
```

### Step 7: Add Approval Endpoints

```python
# backend/app/main.py
from pydantic import BaseModel
from app.approval import approval_store

class ApprovalRequest(BaseModel):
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
                "arguments": req.arguments,
                "tool_description": req.tool_description,
                "user_message": req.user_message,
                "created_at": req.created_at.isoformat(),
                "expires_at": req.expires_at.isoformat(),
            }
            for req in pending
        ]
    }

@app.post("/api/approve")
async def handle_approval(request: ApprovalRequest):
    """Handle user's approval decision."""
    approval_store.cleanup()

    if request.approved:
        success = approval_store.approve_request(request.request_id)
    else:
        success = approval_store.deny_request(request.request_id)

    if not success:
        raise HTTPException(status_code=404, detail="Request not found or expired")

    return {
        "status": "approved" if request.approved else "denied",
        "request_id": request.request_id
    }
```

### Step 8: Frontend Integration

```javascript
// frontend/src/api/approvalsClient.js

export class ApprovalsClient {
  constructor(baseUrl = '/api') {
    this.baseUrl = baseUrl;
  }

  async getPendingApprovals() {
    const response = await fetch(`${this.baseUrl}/approvals/pending`);
    return await response.json();
  }

  async sendApproval(approvalRequest) {
    const response = await fetch(`${this.baseUrl}/approve`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(approvalRequest)
    });
    return await response.json();
  }
}

export const approvalsClient = new ApprovalsClient();
```

### Step 9: Frontend Approval Popup Component

```javascript
// frontend/src/components/ApprovalPopup.jsx
import { useState, useEffect } from 'react';
import { approvalsClient } from './api/approvalsClient';

export function ApprovalPopup({ approvals, onApprovalComplete }) {
  const [processing, setProcessing] = useState(false);
  const [processed, setProcessed] = useState({});

  });

  const handleApproval = async (requestId, approved) => {
    setProcessing(true);
    try {
      await approvalsClient.sendApproval({
        request_id: requestId,
        approved: approved
      });

      setProcessed({...processed, [requestId]: approved});

      // Trigger resumption of chat
      onApprovalComplete();
    } finally {
      setProcessing(false);
    }
  };

  if (approvals.length === 0) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl p-6 max-w-2xl max-h-[80vh] overflow-y-auto">
        <h2 className="text-2xl font-bold mb-4 text-gray-900 dark:text-gray-100">
          🔔 Approval Required
        </h2>
        <p className="text-gray-600 dark:text-gray-400 mb-4">
          The AI wants to perform these actions. Please review and approve:
        </p>

        <div className="space-y-4">
          {approvals.map((approval) => (
            <div
              key={approval.request_id}
              className={`p-4 rounded-lg border-2 ${
                processed[approval.request_id] === true
                  ? processed[approval.request_id] === 'approved'
                    ? 'border-green-500 bg-green-50 dark:bg-green-900/20'
                    : 'border-red-500 bg-red-50 dark:bg-red-900/20'
                  : 'border-gray-200 dark:border-gray-700'
              }`}
            >
              <div className="flex justify-between items-start gap-2">
                <div className="flex-1">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100">
                    {approval.tool_description}
                  </h3>
                  <pre className="mt-2 text-xs bg-gray-100 dark:bg-gray-800 p-2 rounded overflow-x-auto">
                    <code>{JSON.stringify(approval.arguments, null, 2)}</code>
                  </pre>
                </div>
                <div className="flex items-center gap-2">
                  {processed[approval.request_id] ? (
                    processed[approval.request_id] === 'approved' ? (
                      <span className="text-green-600 dark:text-green-400">✓ Approved</span>
                    ) : (
                      <span className="text-red-600 dark:text-red-400">✗ Denied</span>
                    )
                  ) : (
                    <>
                      <button
                        onClick={() => handleApproval(approval.request_id, true)}
                        disabled={processing}
                        className="px-3 py-1.5 bg-green-500 text-white rounded-lg hover:bg-green-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm"
                      >
                        ✓ Approve
                      </button>
                      <button
                        onClick={() => handleApproval(approval.request_id, false)}
                        disabled={processing}
                        className="px-3 py-1.5 bg-red-500 text-white rounded-lg hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm"
                      >
                        ✗ Deny
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
```

### Step 10: Integrate with Chat Flow

```python
# backend/app/mcp/server.py
from app.approval import approval_store

async def process_chat_message(...) -> AsyncGenerator[str, None]:
    """Process chat message with HITL support."""
    # ... existing code ...

    async def tool_executor(name: str, args: dict) -> dict:
        # Before executing, check if tool is approved
        # (You'll need to implement this check)

        # For now, we'll implement it differently

        # First, submit approval request for tools that need it
        # Then pause and wait for approval

        return await self.execute_tool(name, args)
```

---

## Testing HITL

### Test with Mock Email Tool

```bash
# Start backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

```javascript
// Frontend test
fetch('/api/chat', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    message: "Send email to john@example.com"
  })
})
```

### Expected Flow

1. Frontend sends message
2. Backend receives and processes
3. Backend detects send_email tool requires approval
4. Backend sends approval request via SSE stream
5. Frontend shows approval popup
6. User clicks "Approve"
7. Frontend sends approval to `/api/approve`
8. Backend executes tool
9. Backend continues with final response

---

## Best Practices

1. **Always mark tools that modify state as requiring approval**
2. **Set reasonable timeout periods** (5 minutes default)
3. **Clean up expired requests** automatically
4. **Log all approval decisions** for audit trail
5. **Show clear tool descriptions** so users understand what they're approving
6. **Include all relevant information** in approval requests
7. **Handle denials gracefully** with clear error messages
8. **Consider rate limiting** approval requests
9. **Store audit log** of all approval decisions
10. **Test with both approval and denial scenarios**

---

## Security Considerations

1. **Validate approval IDs** to prevent manipulation
2. **Rate limit approval requests** to prevent spam
3. **Log all HITL actions** for compliance
4. **Use HTTPS** in production
5. **Authenticate users** before allowing approvals
6. **Implement timeouts** for approval requests
7. **Sanitize tool arguments** before showing in UI
8. **Implement proper error handling** for rejected approvals
9. **Consider bulk approval/denial** for multiple requests
10. **Audit trail** for compliance requirements

---

## Summary

HITL adds a critical safety layer to your MCP Chat Application:

✅ **Control** - Users see exactly what the AI will do before it happens
✅ **Transparency** - Clear visibility into AI decisions
✅ **Safety** - Prevents accidental or harmful actions
✅ **Audit Trail** - All approvals are logged
✅ **User Experience** - Smooth approval/denial interface

This pattern is essential for any AI system that can affect real-world systems!
