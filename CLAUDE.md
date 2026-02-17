# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Backend (Python/FastAPI)
```bash
cd backend

# Activate virtual environment (created at backend/venv/)
source venv/bin/activate  # Windows: venv\Scripts\activate

# Run development server with auto-reload
uvicorn app.main:app --reload

# Or with explicit host/port
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Install dependencies (if needed)
pip install -r requirements.txt
```

### Frontend (React/Vite)
```bash
cd frontend

# Run development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Install dependencies (if needed)
npm install
```

### Environment Setup
Copy `backend/.env.example` to `backend/.env` and set `OPENROUTER_API_KEY` (required for LLM functionality).

## Architecture Overview

This is an MCP (Model Context Protocol) demonstration app using **Streamable HTTP transport** (SSE), **not STDIO**. The architecture consists of four layers:

1. **MCP Layer** (`app/mcp/`): JSON-RPC 2.0 protocol implementation
2. **Tool Layer** (`app/tools/`): Executable tools with JSON Schema validation
3. **Data Layer** (`app/data/`): Mock data generators (cities, flights, etc.)
4. **LLM Layer** (`app/llm/`): OpenRouter integration via OpenAI SDK

### Request Flow

```
Frontend → POST /api/chat → FastAPI
                            ↓
                    mcp_server.process_chat_message()
                            ↓
                    llm_client.chat_completion_with_tools()
                            ↓
                    ┌───────────────────────┐
                    │ 1. Send message + tools │
                    ↓                         │
                 LLM returns tool_call?       │
                    │ Yes                     │
                    ↓                         │
              Tool requires approval? ────────┤
                    │ Yes    │ No              │
                    ↓        │                 │
          Create approval request             │
                    │        │                 │
                    ↓        │                 │
          Stream approval notice              │
                    │        │                 │
                    ↓        │                 │
          Wait for user decision              │
                    │        │                 │
                    ↓        │                 │
          Execute (if approved) ──────────────┤
                    ↓                         │
              Send tool results ──────────────┤
                    ↓                         │
              Stream final response ──────────┘
                    ↓
              SSE chunks to frontend
```

## MCP Implementation

### JSON-RPC 2.0 (`app/mcp/protocol.py`)

Standard JSON-RPC 2.0 with MCP-specific models:
- `JSONRPCRequest`: Base request with `jsonrpc`, `id`, `method`, `params`
- `JSONRPCResponse`: Response with `result` or `error`
- `MCPTool`: Tool definition with `name`, `description`, `inputSchema`, `requiresApproval`
- `MCPErrorCode`: Standard error codes (-32700 to -32603)

### MCP Server (`app/mcp/server.py`)

The `MCPServer` class handles:
- **Tool registration**: Tools stored in `self._tools` dict
- **Request routing**: `handle_request()` dispatches to method handlers
- **Supported methods**: `tools/list`, `tools/call`, `ping`
- **Chat processing**: `process_chat_message()` orchestrates LLM + tool flow

**Key insight**: The `process_chat_message()` method is where the full LLM interaction happens - it handles the conversation with tools automatically via `llm_client.chat_completion_with_tools()`.

### SSE Transport (`app/mcp/transport.py`)

`SSETransport` converts between HTTP and JSON-RPC:
- `parse_request()`: Validates JSON-RPC format
- `stream_response()`: Wraps async generator in `EventSourceResponse`
- Not directly used by `/api/chat` endpoint (uses `StreamingResponse` directly)

## Tool System

### Base Tool Interface (`app/tools/base.py`)

All tools inherit from `BaseTool` with:
```python
@property
def name(self) -> str: ...
@property
def description(self) -> str: ...
@property
def input_schema(self) -> dict: ...  # JSON Schema
@property
def requires_approval(self) -> bool: ...  # Default: False
async def execute(self, **kwargs) -> dict: ...
```

The `input_schema` must be valid JSON Schema - it's used by the LLM to validate parameters before calling the tool.

The `requires_approval` property (default `False`) indicates whether the tool requires human approval before execution. Tools that perform sensitive operations (email, file deletion, etc.) should return `True`.

### Tool Registration Pattern

In `MCPServer._register_default_tools()`:
```python
def register_tool(self, tool: BaseTool):
    self._tools[tool.name] = tool
```

To add a tool:
1. Create class extending `BaseTool` in `app/tools/`
2. Import and register in `_register_default_tools()`
3. Tool automatically appears in `tools/list` and is available to LLM

### Weather Tool Example

`app/tools/weather.py` demonstrates:
- Mock data generation (no external API)
- Structured response with location, temperature, condition
- Input validation via JSON Schema

### Home Loan Calculator Tool

`app/tools/loan_calculator.py` demonstrates:
- Financial calculation using standard amortization formula
- Required parameters: `loan_amount`, `years`, `interest_rate`
- Formatted output with currency values and descriptions

### Joke Tool

`app/tools/joke_tool.py` demonstrates:
- Real API call to official-joke-api.appspot.com
- Category filtering (Programming, Miscellaneous, Dark, Pun, Spooky, Christmas)
- No external API key required

### Flight Booking System (NEW)

The flight booking system is a multi-step tool flow demonstrating:
- **Search Tool** (`app/tools/flight_search_tool.py`): Search flights between cities on a specific date
  - Supports relative dates: "tomorrow", "this Sunday", "next Monday"
  - Date normalization via `_normalize_date()` method
  - Returns 3-4 flight options with airlines, times, prices
  - Mock data from `app/data/flight_data.py`

- **Booking Tool** (`app/tools/flight_booking_tool.py`): Books a selected flight
  - Requires approval (HITL flow)
  - Only `flight_id` required (other params use defaults)
  - Generates PNR and booking confirmation

- **Flight Data Module** (`app/data/flight_data.py`):
  - 15 Indian cities with airport codes and zones
  - 4 airlines with pricing multipliers and colors
  - Route durations and base prices
  - `generate_flights()` creates realistic flight options

**Available Tools:**
- `get_weather`: Current weather for a location (mock)
- `calculate_home_loan`: Loan EMI calculator
- `send_email`: Send email (requires approval, mock)
- `get_joke`: Fetch jokes by category (real API)
- `search_flights`: Search flights between cities
- `book_selected_flight`: Book a flight by flight_id (requires approval)

### Send Email Tool (Approval Required)

`app/tools/email_tool.py` demonstrates:
- Mock email sending requiring human approval before execution
- `requires_approval` returns `True` to trigger HITL flow
- Required parameters: `to`, `subject`, `body`

## Human-in-the-Loop (HITL) System

The HITL system adds human oversight for sensitive tool executions. When an AI requests a tool that requires approval, the system pauses and waits for user confirmation.

### Architecture Components

**Approval Store (`app/approval.py`):**
- `ApprovalRequest` model tracks request lifecycle (pending → approved/denied/expired → completed)
- `ApprovalStore` provides in-memory storage with 5-minute timeout
- Automatic cleanup of expired requests

**Request Flow with HITL:**
```
User: "Send email to john@example.com"
    ↓
LLM decides to call send_email tool
    ↓
Backend checks requires_approval=True
    ↓
Creates approval request → Streams "🔔 Human Approval Required"
    ↓
Frontend polls GET /api/approvals/pending
    ↓
ApprovalPopup appears with tool details
    ↓
User clicks Approve/Deny → POST /api/approve
    ↓
Backend executes (or skips) tool → Continues chat
```

### Creating Approval-Required Tools

```python
class MySensitiveTool(BaseTool):
    @property
    def name(self) -> str:
        return "sensitive_operation"

    @property
    def description(self) -> str:
        return "Performs a sensitive operation"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "target": {"type": "string"},
            },
            "required": ["target"],
        }

    @property
    def requires_approval(self) -> bool:
        return True  # Trigger HITL flow

    async def execute(self, target: str) -> dict:
        return {"success": True, "target": target}
```

### HITL API Endpoints

- `GET /api/approvals/pending` - Returns all pending approval requests
- `POST /api/approve` - Submit approval decision (`{request_id, approved}`)

### Frontend Integration

The frontend automatically detects approval requests in the SSE stream and polls for pending approvals. Key components:

- `frontend/src/api/approvalsClient.js` - API client for approval endpoints
- `frontend/src/components/ApprovalPopup.jsx` - Modal for displaying approvals
- `frontend/src/hooks/useMCPServer.js` - Manages approval polling state (polls every 2 seconds)

### Frontend Modal Components

The app uses modal popups for interactive flows:

- **FlightOptionsModal** (`frontend/src/components/FlightOptionsModal.jsx`): Displays flight search results with clickable cards for selection
- **BookingConfirmationModal** (`frontend/src/components/BookingConfirmationModal.jsx`): Displays booking confirmation with PNR, flight details, and copy-to-clipboard button
- **ApprovalPopup** (`frontend/src/components/ApprovalPopup.jsx`): Displays pending approval requests with Approve/Deny buttons

Modals are triggered by structured data markers in the SSE stream:
- `<!-- STRUCTURED_FLIGHT_OPTIONS: {...} -->`
- `<!-- STRUCTURED_BOOKING_CONFIRMATION: {...} -->`

These markers are parsed from the response and hidden from the chat display via regex replacement in `useMCPServer.js`.

## LLM Integration

### OpenRouter Client (`app/llm/openrouter_client.py`)

Uses `AsyncOpenAI` from the `openai` package with:
- `base_url="https://openrouter.ai/api/v1"`
- `api_key` from environment

**Critical method**: `chat_completion_with_tools()`
1. Formats MCP tools as OpenAI function calls
2. Sends initial message with tools
3. If LLM returns `tool_calls`:
   - Checks if tools require approval (`requiresApproval` flag)
   - Creates approval requests for sensitive tools
   - Yields formatted approval message to frontend
   - Polls for approval status (2s intervals, 5min timeout)
   - Executes only approved tools, handles denied gracefully
4. Sends tool results back to LLM
5. Streams final response token-by-token

The `tool_executor` callback is passed from `mcp_server.process_chat_message()` and bridges the LLM layer to the tool layer.

### Model Configuration

Default model: `meta-llama/llama-3.1-8b-instruct` in `app/config.py`. This model was chosen for better function calling capabilities. Change `DEFAULT_MODEL` to use any OpenRouter-supported model.

## Frontend Architecture

### Styling System (Tailwind CSS)

The frontend uses **Tailwind CSS v3** with:
- **Dark mode** (default) via `darkMode: 'class'`
- **Theme provider** using `next-themes` for dark/light mode switching
- **Purple gradient theme**: `#667eea` → `#764ba2`
- **Glassmorphism effects** via `.glass` utility class
- **Custom animations**: `slide-in`, `pulse-slow`, `blink`

**Important**: When adding Tailwind classes, use the `@apply` directive in CSS files or utility classes in JSX. Dark mode variants use the `dark:` prefix.

### Theme Components

- **ThemeProvider.jsx** (`src/components/ThemeProvider.jsx`): Wraps app with `next-themes` provider
- **ThemeToggle.jsx** (`src/components/ThemeToggle.jsx`): Animated sun/moon toggle button

### API Client (`frontend/src/api/mcpClient.js`)

`MCPClient` class with:
- `sendMessage()`: POST to `/api/chat`, reads SSE stream via `response.body.getReader()`
- `getTools()`: GET `/api/tools`
- `healthCheck()`: GET `/health`

**SSE handling**: Uses native `ReadableStream` API - no EventSource needed because POST with streaming response.

### React Hook (`frontend/src/hooks/useMCPServer.js`)

`useMCPServer()` manages:
- Message state (array of `{role, content}` objects)
- Streaming state (`isStreaming`, `currentStreamingContent`)
- Modal states (`flightOptions`, `bookingConfirmation`)
- Approval polling state (2-second interval)
- Error handling and request cancellation

Conversation history is maintained and sent with each message for context.

### React Markdown Components

**Critical**: The newer version of `react-markdown` (v10+) does NOT accept `className` prop directly on `<ReactMarkdown>`. Instead, wrap it in a div:

```jsx
// ❌ Wrong - will throw error
<ReactMarkdown className="prose" content={text} />

// ✅ Correct - wrap in div
<div className="prose">
  <ReactMarkdown components={{...}}>{text}</ReactMarkdown>
</div>
```

**Components**:
- **ChatMessage.jsx**: Displays messages with markdown rendering, role-based styling
- **StreamingText.jsx**: Streaming text with cursor animation for in-progress responses
- **MessageList.jsx**: Scrollable message list with auto-scroll
- **ChatInput.jsx**: Input form with textarea, send/stop buttons
- **FlightOptionsModal.jsx**: Flight search results modal with clickable selection cards
- **BookingConfirmationModal.jsx**: Booking confirmation modal with PNR display and copy button
- **ApprovalPopup.jsx**: HITL approval modal with Approve/Deny buttons

### Tailwind Configuration (`tailwind.config.js`)

Custom theme extends:
- Purple color palette (50-900)
- Gradient backgrounds for brand identity
- Custom animations (slide-in, blink, shimmer, float)
- Custom backdrop blur (xs)
- Custom transition durations (250ms, 350ms)

## Key Design Patterns

1. **Singleton instances**: `mcp_server`, `llm_client`, `mcpClient`, `approval_store` - created once at module import
2. **Async generators**: Used throughout for streaming (LLM responses, SSE)
3. **Pydantic models**: All request/response validation via `pydantic.BaseModel`
4. **Tool executor callback**: Decouples LLM layer from tool layer
5. **Theme context**: `next-themes` provides dark/light mode with localStorage persistence
6. **HITL polling**: Frontend polls `/api/approvals/pending` every 2 seconds when approval requests detected
7. **Approval lifecycle**: Request created → pending → approved/denied/expired → completed
8. **Structured data markers**: Tools can embed structured data in responses using HTML comment markers that frontend parses to trigger modals

## Common Tasks

### Debugging tool calls
Check `app/mcp/server.py:execute_tool()` - it logs tool names and arguments. The LLM decision to call tools happens in `chat_completion_with_tools()`.

### Adding a new tool
1. Create class in `app/tools/` extending `BaseTool`
2. Implement required properties and `execute()` method
3. Register in `MCPServer._register_default_tools()`

### Adding SSE endpoints
Use `StreamingResponse` with an async generator:
```python
async def generate():
    async for chunk in some_source:
        yield chunk
return StreamingResponse(generate(), media_type="text/event-stream")
```

### Modifying tool schema
The `input_schema` property must be valid JSON Schema. The LLM uses this to understand what parameters the tool accepts and validate user input.

### Adding new Tailwind styles
1. For utility classes: Add to `tailwind.config.js` under `theme.extend`
2. For component styles: Use Tailwind classes in JSX
3. For reusable styles: Add to `src/index.css` with `@layer components`

### Troubleshooting Tailwind CSS
If Tailwind classes don't work:
1. Check `tailwind.config.js` content paths include your file
2. For v3: Ensure `postcss.config.js` uses `tailwindcss: {}` plugin
4. For react-markdown: Wrap in div, don't use className prop
5. Clear vite cache: `rm -rf node_modules/.vite`

### Debugging date parsing
Flight search uses `_normalize_date()` in `flight_search_tool.py` which handles relative dates like "tomorrow", "this Sunday", "next Monday". Check logs for date parsing issues.

## Docker Deployment

Dockerfiles are provided for both backend and frontend:

```bash
# Build and run backend
cd backend
docker build -t mcp-backend .
docker run -p 8000:8000 --env-file .env mcp-backend

# Build and run frontend
cd frontend
docker build -t mcp-frontend .
docker run -p 5173:5173 mcp-frontend
```

## Testing API Endpoints

Swagger/OpenAPI spec: `openapi.yaml`
Postman collection: `postman-collection.json`

Quick test with curl:
```bash
# Health check
curl http://localhost:8000/health

# List tools (includes requiresApproval flag)
curl http://localhost:8000/api/tools

# Send message (streaming - use -N to disable buffering)
curl -N http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What'\''s the weather in Tokyo?"}'

# Test HITL flow (requires frontend for full approval flow)
curl http://localhost:8000/api/approvals/pending
```
```
