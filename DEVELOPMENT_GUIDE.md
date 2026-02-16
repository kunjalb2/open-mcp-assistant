# MCP Chat Application - Complete Development Guide

This guide explains step-by-step how to build the MCP Chat Application from scratch, designed for beginners who are new to Python and AI development.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Understanding the Architecture](#understanding-the-architecture)
3. [Project Setup](#project-setup)
4. [Backend Development](#backend-development)
5. [Frontend Development](#frontend-development)
6. [Testing the Application](#testing-the-application)
7. [Flow of Execution](#flow-of-execution)
8. [Adding New Features](#adding-new-features)

---

## Prerequisites

Before starting, ensure you have:

- **Python 3.10+** - Download from [python.org](https://www.python.org/downloads/)
- **Node.js 18+** - Download from [nodejs.org](https://nodejs.org/)
- **OpenRouter API Key** - Get free key at [openrouter.ai](https://openrouter.ai/)
- **Code Editor** - VS Code recommended with Python and JavaScript extensions
- **Basic Knowledge** - Understanding of variables, functions, and basic web concepts

### What is MCP?

**MCP (Model Context Protocol)** is a standard that allows AI models to use external tools. Think of it like this:
- Without MCP: AI can only talk to you
- With MCP: AI can use tools (get weather, calculate loans, search databases, etc.)

---

## Understanding the Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                              │
│                    (React Frontend)                             │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────────┐   │
│  │ Chat Input │  │ Message List │  │ Theme Toggle        │   │
│  └────────────┘  └──────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                │ HTTP POST (user message)
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FASTAPI BACKEND                            │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    FastAPI Routes                        │   │
│  │  • POST /api/chat       - Main chat endpoint            │   │
│  │  • GET  /api/tools      - List available tools         │   │
│  │  • POST /api/mcp        - Direct MCP JSON-RPC endpoint │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                │                                 │
│                                ▼                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   MCP Server Layer                       │   │
│  │  • Tool registration and management                     │   │
│  │  • Request routing (JSON-RPC 2.0)                      │   │
│  │  • Chat message orchestration                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                │                                 │
│          ┌─────────────────────┼─────────────────────┐         │
│          ▼                     ▼                     ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  Tool Layer  │    │   LLM Layer  │    │  MCP Protocol    │  │
│  │              │    │              │    │                  │  │
│  │ • Weather    │    │ • OpenRouter │    │ • JSON-RPC 2.0   │  │
│  │ • Loan Calc  │    │ • OpenAI SDK │    │ • Tool Schema    │  │
│  │ • + More     │    │ • Streaming  │    │ • Error Codes    │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                │ API Call
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     OPENROUTER API                              │
│                   (LLM Provider)                                │
│  • GPT-4, Claude, Gemini, and more                             │
│  • Tool calling support                                        │
└─────────────────────────────────────────────────────────────────┘
```

### Request Flow Diagram

```
User: "What's the weather in Tokyo?"
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 1: Frontend sends POST /api/chat                         │
│   Body: { "message": "What's the weather in Tokyo?" }         │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 2: FastAPI route receives request                         │
│   - Calls mcp_server.process_chat_message()                   │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 3: MCP Server orchestrates the flow                      │
│   - Gets list of available tools (Weather, Loan Calculator)  │
│   - Creates tool_executor callback                            │
│   - Calls llm_client.chat_completion_with_tools()             │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 4: LLM Client sends message to OpenRouter                │
│   - Formats tools as OpenAI function calls                    │
│   - Sends: { role: "user", content: "..." } + tools          │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 5: OpenRouter LLM analyzes and responds                  │
│   Response: {                                                  │
│     tool_calls: [{                                            │
│       function: { name: "get_weather",                        │
│                   arguments: '{"location": "Tokyo"}' }        │
│     }]                                                         │
│   }                                                             │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 6: LLM Client executes the tool via tool_executor        │
│   - Calls tool_executor("get_weather", {location: "Tokyo"})   │
│   - MCP Server routes to WeatherTool.execute()               │
│   - Returns: { temp: 22, condition: "Sunny", location: ... } │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 7: LLM Client sends tool result back to OpenRouter        │
│   - Appends tool result to messages                           │
│   - Requests final streaming response                         │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 8: OpenRouter streams final response                     │
│   Chunks: "The", "weather", "in", "Tokyo", "is", "22°C" ...   │
└──────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 9: Each chunk is sent to frontend via SSE                │
│   - Frontend receives chunks in real-time                     │
│   - Displays as they arrive                                   │
└──────────────────────────────────────────────────────────────┘
```

---

## Project Setup

### 1. Create Project Structure

Open your terminal and create the project folder:

```bash
# Create main project directory
mkdir kunjal-mcp
cd kunjal-mcp

# Create backend directory
mkdir backend
cd backend

# Create Python virtual environment
# (This creates an isolated space for Python packages)
python3 -m venv venv

# Activate virtual environment
# On Windows: venv\Scripts\activate
source venv/bin/activate

# Go back to project root
cd ..
```

### 2. Initialize Backend

```bash
cd backend

# Create requirements.txt file
cat > requirements.txt << 'EOF'
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
openai==1.3.5
python-dotenv==1.0.0
EOF

# Install dependencies
pip install -r requirements.txt

# Create .env file
cat > .env << 'EOF'
OPENROUTER_API_KEY=your-key-here
FRONTEND_URL=http://localhost:5173
HOST=0.0.0.0
PORT=8000
RELOAD=true
EOF
```

**Note:** Replace `your-key-here` with your actual OpenRouter API key.

### 3. Initialize Frontend

```bash
# Go to project root
cd ..

# Create frontend using Vite
npm create vite@latest frontend -- --template react

# Install frontend dependencies
cd frontend
npm install

# Install additional dependencies
npm install react-markdown remark-gfm rehype-raw next-themes
npm install -D tailwindcss postcss autoprefixer
npm install -D @tailwindcss/typography @tailwindcss/forms tailwindcss-animate

# Go back to project root
cd ..
```

---

## Backend Development

We'll build the backend layer by layer, starting from the foundation.

### Layer 1: Configuration (app/config.py)

**Why:** Central configuration management makes it easy to change settings without modifying code.

```python
# backend/app/config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration."""

    # OpenRouter settings
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
    DEFAULT_MODEL = "openai/gpt-4o-mini"

    # Server settings
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))
    RELOAD = os.getenv("RELOAD", "true").lower() == "true"

    # Frontend URL for CORS
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

    def validate(self):
        """Validate required configuration."""
        if not self.OPENROUTER_API_KEY:
            return False, "OPENROUTER_API_KEY is required"
        return True, None

# Singleton instance
config = Config()
```

### Layer 2: MCP Protocol (app/mcp/protocol.py)

**Why:** MCP uses JSON-RPC 2.0, a standard protocol for remote procedure calls. This defines the data structures.

```python
# backend/app/mcp/protocol.py
from pydantic import BaseModel
from typing import Any, Optional
from enum import IntEnum

class MCPErrorCode(IntEnum):
    """MCP error codes following JSON-RPC 2.0 spec."""
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603

class JSONRPCError(BaseModel):
    """JSON-RPC error object."""
    code: int
    message: str
    data: Any = None

class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 request."""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    method: str
    params: Optional[dict] = None

class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 response."""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[JSONRPCError] = None

class MCPTool(BaseModel):
    """MCP tool definition."""
    name: str
    description: str
    inputSchema: dict
```

### Layer 3: Base Tool Interface (app/tools/base.py)

**Why:** All tools must follow the same interface. This is the "contract" that every tool must implement.

```python
# backend/app/tools/base.py
from abc import ABC, abstractmethod
from typing import Any

class BaseTool(ABC):
    """Base class for all MCP tools."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name used to identify it."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description shown to the LLM."""
        pass

    @property
    @abstractmethod
    def input_schema(self) -> dict:
        """JSON Schema for tool parameters."""
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> dict[str, Any]:
        """Execute the tool with given parameters."""
        pass
```

### Layer 4: Example Tool - Weather (app/tools/weather.py)

**Why:** A concrete example showing how to implement a tool.

```python
# backend/app/tools/weather.py
import random
from app.tools.base import BaseTool

class WeatherTool(BaseTool):
    """Get weather information for a location."""

    @property
    def name(self) -> str:
        return "get_weather"

    @property
    def description(self) -> str:
        return "Get the current weather for a location"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name, e.g. Tokyo, London, New York"
                }
            },
            "required": ["location"]
        }

    async def execute(self, location: str) -> dict:
        """Get weather for location (mock data)."""
        # Mock weather data
        conditions = ["Sunny", "Cloudy", "Rainy", "Partly Cloudy"]
        return {
            "location": location,
            "temperature": random.randint(15, 30),
            "condition": random.choice(conditions),
            "humidity": random.randint(40, 80)
        }
```

### Layer 5: LLM Client (app/llm/openrouter_client.py)

**Why:** This handles communication with OpenRouter and manages tool execution.

Key concepts:
- **Async/Await**: Python's way to handle concurrent operations
- **Generators**: Functions that can yield multiple values (streaming)

The important method is `chat_completion_with_tools()` which:
1. Sends message to LLM with available tools
2. If LLM wants to use a tool, executes it
3. Sends tool results back
4. Streams the final response

### Layer 6: MCP Server (app/mcp/server.py)

**Why:** The "brain" that coordinates everything.

Key responsibilities:
- Register available tools
- Route incoming requests
- Execute tools
- Orchestrate chat flow

### Layer 7: FastAPI Routes (app/main.py)

**Why:** These are the HTTP endpoints that the frontend calls.

Key endpoints:
- `POST /api/chat` - Main chat endpoint
- `GET /api/tools` - List available tools
- `POST /api/mcp` - Direct MCP JSON-RPC endpoint

---

## Frontend Development

### React Components Structure

```
src/
├── main.jsx              # Entry point, renders App
├── App.jsx               # Main app component
├── index.css             # Tailwind CSS + custom styles
├── components/
│   ├── ThemeProvider.jsx     # Dark/light mode provider
│   ├── ThemeToggle.jsx       # Theme toggle button
│   ├── ChatMessage.jsx       # Display single message
│   ├── StreamingText.jsx     # Streaming text with cursor
│   ├── MessageList.jsx       # List of all messages
│   └── ChatInput.jsx         # Message input form
├── hooks/
│   └── useMCPServer.js       # Custom hook for API calls
└── api/
    └── mcpClient.js          # API client for backend
```

### Component Explanation

**1. App.jsx (Main Container)**
```jsx
- Header with logo and status badge
- Error banner display
- Main content area
- Theme toggle integration
```

**2. useMCPServer.js (Custom Hook)**
```jsx
- Manages chat state (messages, streaming, errors)
- Calls backend API
- Handles streaming responses
- Provides functions to UI (sendMessage, clearMessages)
```

**3. ChatMessage.jsx**
```jsx
- Displays user and assistant messages
- Renders markdown content
- Applies styling based on role
```

**4. ChatInput.jsx**
```jsx
- Text input for user messages
- Send button
- Stop button (during streaming)
- Auto-resize textarea
```

---

## Flow of Execution

### Complete Request Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant FastAPI
    participant MCPServer
    participant LLMClient
    participant OpenRouter
    participant Tool

    User->>Frontend: Type "Weather in Tokyo?"
    Frontend->>FastAPI: POST /api/chat
    FastAPI->>MCPServer: process_chat_message()
    MCPServer->>LLMClient: chat_completion_with_tools()

    Note over LLMClient: Send message with tools
    LLMClient->>OpenRouter: POST chat.completions

    Note over OpenRouter: LLM decides to use tool
    OpenRouter-->>LLMClient: tool_calls: get_weather

    Note over LLMClient: Execute tool
    LLMClient->>MCPServer: tool_executor("get_weather")
    MCPServer->>Tool: execute(location: "Tokyo")
    Tool-->>MCPServer: {temp: 22, condition: "Sunny"}
    MCPServer-->>LLMClient: Tool result

    Note over LLMClient: Send result back
    LLMClient->>OpenRouter: POST with tool result

    Note over OpenRouter: Generate final response
    OpenRouter-->>LLMClient: Stream: "The weather is..."
    LLMClient-->>MCPServer: Yield chunks
    MCPServer-->>FastAPI: Yield chunks
    FastAPI-->>Frontend: SSE chunks
    Frontend->>User: Display in real-time
```

### Backend Execution Flow (With Log Points)

```
┌─────────────────────────────────────────────────────────────┐
│ 1. REQUEST RECEIVED (FastAPI)                               │
│    └─> LOG: [INFO] Received chat request: "Weather in Tokyo?"│
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. MCP SERVER PROCESSING                                    │
│    └─> LOG: [INFO] MCP Server: Processing chat message     │
│    └─> LOG: [INFO] Available tools: get_weather, ...       │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. LLM CLIENT: Initial Request                              │
│    └─> LOG: [INFO] Sending message to OpenRouter           │
│    └─> LOG: [INFO] Tools formatted: 2 tools                │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. TOOL EXECUTION (if needed)                               │
│    └─> LOG: [INFO] Tool call requested: get_weather        │
│    └─> LOG: [INFO] Tool arguments: {"location": "Tokyo"}    │
│    └─> LOG: [INFO] Executing tool...                       │
│    └─> LOG: [INFO] Tool result: {temp: 22, ...}            │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. STREAMING RESPONSE                                       │
│    └─> LOG: [INFO] Starting response stream                │
│    └─> LOG: [DEBUG] Chunk: "The"                           │
│    └─> LOG: [DEBUG] Chunk: "weather"                       │
│    └─> LOG: [DEBUG] Chunk: "in"                            │
│    └─> LOG: [INFO] Stream complete. Total chunks: 15       │
└─────────────────────────────────────────────────────────────┘
```

---

## Adding New Features

### How to Add a New Tool

**Example: Add a Calculator Tool**

1. **Create the tool file** (`backend/app/tools/calculator.py`):

```python
from app.tools.base import BaseTool

class CalculatorTool(BaseTool):
    """Basic calculator tool."""

    @property
    def name(self) -> str:
        return "calculate"

    @property
    def description(self) -> str:
        return "Perform basic math operations"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Math expression like '2+2'"
                }
            },
            "required": ["expression"]
        }

    async def execute(self, expression: str) -> dict:
        try:
            result = eval(expression)
            return {"expression": expression, "result": result}
        except Exception as e:
            return {"error": str(e)}
```

2. **Register in MCP Server** (`backend/app/mcp/server.py`):

```python
from app.tools.calculator import CalculatorTool

def _register_default_tools(self):
    self.register_tool(WeatherTool())
    self.register_tool(HomeLoanCalculatorTool())
    self.register_tool(CalculatorTool())  # Add this line
```

3. **Test it!**
   - Start the backend
   - Send message: "What is 25 * 4?"
   - Watch the logs to see tool execution

---

## Testing the Application

### Manual Testing Steps

1. **Start Backend**:
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

2. **Start Frontend**:
```bash
cd frontend
npm run dev
```

3. **Test in Browser**:
   - Open http://localhost:5173
   - Try: "What's the weather in Tokyo?"
   - Try: "Calculate 25 * 4"

### Understanding Logs

When you send a message, watch the terminal logs:

```
[INFO] 2024-01-15 10:30:00 - Received chat request
[INFO] 2024-01-15 10:30:00 - MCP Server: Processing chat message
[INFO] 2024-01-15 10:30:01 - Sending to OpenRouter with 2 tools
[INFO] 2024-01-15 10:30:02 - Tool call requested: get_weather
[INFO] 2024-01-15 10:30:02 - Executing get_weather with: {"location": "Tokyo"}
[INFO] 2024-01-15 10:30:02 - Tool result: {"location": "Tokyo", "temperature": 22}
[INFO] 2024-01-15 10:30:03 - Starting response stream
[INFO] 2024-01-15 10:30:04 - Stream complete. Total chunks: 12
```

---

## Key Concepts Explained

### Async/Await

**Why use it?**
- Allows server to handle multiple requests at once
- Essential for streaming responses
- Prevents blocking while waiting for LLM API

**Example:**
```python
# Without async (blocks while waiting)
def get_data():
    response = api_call()  # Waits here
    return response

# With async (doesn't block)
async def get_data():
    response = await api_call()  # Can handle other requests while waiting
    return response
```

### Generators (yield)

**Why use them?**
- Send data as it becomes available (streaming)
- Memory efficient (don't need to store everything)
- Better user experience (real-time updates)

**Example:**
```python
# Regular function (returns everything at once)
def get_response():
    data = []
    for i in range(5):
        data.append(f"chunk {i}")
    return data  # Waits for all data

# Generator (yields as it goes)
async def get_response_stream():
    for i in range(5):
        yield f"chunk {i}"  # Sends immediately
```

### JSON-RPC 2.0

**What is it?**
- A standard protocol for remote procedure calls
- Uses JSON for data format
- Defines request/response structure

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": {"location": "Tokyo"}
  }
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "result": {
    "location": "Tokyo",
    "temperature": 22
  }
}
```

---

## Troubleshooting

### Common Issues

**1. "Module not found" error**
```bash
# Solution: Make sure virtual environment is activated
source venv/bin/activate

# Solution: Install dependencies
pip install -r requirements.txt
```

**2. "CORS error" in frontend**
```python
# Solution: Check frontend URL in .env
FRONTEND_URL=http://localhost:5173

# Solution: Check CORS middleware in main.py
```

**3. "Tool not found"**
```python
# Solution: Make sure tool is registered
def _register_default_tools(self):
    self.register_tool(YourTool())  # Add this line
```

---

## Next Steps

Now that you understand the basics:

1. **Add more tools** - Try adding a calculator, joke generator, etc.
2. **Improve UI** - Add typing indicators, better error handling
3. **Add persistence** - Save chat history to database
4. **Add authentication** - User login system
5. **Deploy** - Deploy to production (Railway, Vercel, etc.)

---

## Additional Resources

- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **React Documentation**: https://react.dev/
- **OpenRouter Docs**: https://openrouter.ai/docs
- **Tailwind CSS**: https://tailwindcss.com/docs
- **Python Async**: https://docs.python.org/3/library/asyncio.html

---

**Remember:** This guide is for learning. Don't worry if you don't understand everything at first. Code, experiment, break things, and learn from mistakes!
