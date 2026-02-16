# MCP Endpoint Guide: `/api/chat` vs `/api/mcp`

## Table of Contents
1. [Overview](#overview)
2. [High-Level Comparison](#high-level-comparison)
3. [Deep Dive: `/api/chat`](#deep-dive-apichat)
4. [Deep Dive: `/api/mcp`](#deep-divie-apimcp)
5. [Visual Diagrams](#visual-diagrams)
6. [Using with Claude Desktop](#using-with-claude-desktop)
7. [Practical Examples](#practical-examples)

---

## Overview

Your MCP Chat Application exposes **two different endpoints** for interacting with the backend:

| Endpoint | Purpose | Abstraction Level | Primary Use Case |
|----------|---------|-------------------|------------------|
| `/api/chat` | Chat with AI | High-Level | Web UI, chat applications |
| `/api/mcp` | Direct MCP protocol | Low-Level | MCP clients (Claude Desktop, Cursor, etc.) |

---

## High-Level Comparison

```
┌────────────────────────────────────────────────────────────────────────┐
│                         YOUR BACKEND                                 │
│                                                                        │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                                                               │  │
│  │   ┌──────────────────┐      ┌──────────────────┐              │  │
│  │   │                  │      │                  │              │  │
│  │   │   /api/chat      │      │   /api/mcp       │              │  │
│  │   │                  │      │                  │              │  │
│  │   │  High-Level      │      │  Low-Level       │              │  │
│  │   │  Chat Endpoint   │      │  MCP Protocol     │              │  │
│  │   │                  │      │  Endpoint         │              │  │
│  │   └──────────────────┘      └──────────────────┘              │  │
│  │             │                        │                       │  │
│  │             ▼                        ▼                       │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │                                                      │   │  │
│  │  │              MCP Server Layer                        │   │  │
│  │  │                                                      │   │  │
│  │  │   • Tool Registry                                     │   │  │
│  │  │   • Request Router                                   │   │  │
│  │  │   • Chat Orchestrator                                │   │  │
│  │  │                                                      │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │                           │                                 │        │  │
│  │                           ▼                                 │        │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │               Tools + LLM Client                      │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │                                                               │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                        │
│  ┌───────────────────────────┐        ┌───────────────────────────┐  │
│  │                           │        │                           │  │
│  │   React Frontend           │        │   Claude Desktop          │  │
│  │   (Web Chat UI)            │        │   (MCP Client)            │  │
│  │                           │        │                           │  │
│  │   Uses: /api/chat         │        │   Uses: /api/mcp           │  │
│  │                           │        │                           │  │
│  └───────────────────────────┘        └───────────────────────────┘  │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Deep Dive: `/api/chat`

### What It Is

A **high-level chat endpoint** that provides a complete chat experience. Think of it as a "one-stop-shop" for chatting with the AI.

### Characteristics

| Feature | Description |
|---------|-------------|
| **Input** | Simple message + conversation history |
| **Processing** | Automatic (LLM + tools handled for you) |
| **Output** | Streaming response (real-time text) |
| **Complexity** | Low (easy to use) |
| **Control** | Low (backend controls everything) |

### Request Format

```json
POST /api/chat
Content-Type: application/json

{
  "message": "What's the weather in Tokyo?",
  "conversation_history": [
    {
      "role": "user",
      "content": "Hello"
    },
    {
      "role": "assistant",
      "content": "Hi! How can I help you?"
    }
  ]
}
```

### Response Format

**SSE Stream** (Server-Sent Events) - Real-time text chunks:

```
data: The
data: weather
data: in
data: Tokyo
data: is
data: 22°C
data: and
data: sunny.
```

### What Happens Behind the Scenes

```
User sends message
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 1. Backend receives message                             │
│  • Logs the request                                     │
│  • Validates input                                       │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 2. Backend sends to LLM with available tools            │
│  • Formats message                                       │
│  • Attaches tool definitions                             │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 3. LLM decides whether to use tools                      │
│  • If yes: executes tool automatically                     │
│  • If no: generates response directly                     │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Backend streams response to frontend                 │
│  • Real-time text chunks                                 │
│  • User sees response appear word by word                │
└─────────────────────────────────────────────────────────┘
```

### Code Flow

```python
# backend/app/main.py

@app.post("/api/chat")
async def chat_endpoint(chat: ChatMessage):
    # 1. Receive message
    message = chat.message

    # 2. Process with MCP Server (handles everything)
    async def generate():
        async for chunk in mcp_server.process_chat_message(
            message=message,
            conversation_history=chat.conversation_history
        ):
            yield chunk  # Stream each chunk

    # 3. Return SSE stream
    return StreamingResponse(generate(), media_type="text/event-stream")
```

### When to Use

✅ **Use `/api/chat` when:**
- Building a chat UI (like your React frontend)
- You want automatic tool handling
- You want streaming responses
- You want a simple, easy-to-use API

❌ **Don't use `/api/chat` when:**
- You need direct tool access
- Building an MCP client
- You want manual control over tool execution

---

## Deep Dive: `/api/mcp`

### What It Is

A **low-level MCP protocol endpoint** that implements JSON-RPC 2.0. It's for direct communication with MCP clients.

### Characteristics

| Feature | Description |
|---------|-------------|
| **Input** | JSON-RPC 2.0 request with method + params |
| **Processing** | Manual (you decide what to do) |
| **Output** | JSON (single response, no streaming) |
| **Complexity** | High (requires understanding MCP protocol) |
| **Control** | Complete (you control everything) |

### Request Format

**JSON-RPC 2.0 Structure:**

```json
POST /api/mcp
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": "unique-request-id",
  "method": "tools/list",
  "params": {}
}
```

### Supported Methods

#### 1. `tools/list` - List Available Tools

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "tools/list",
  "params": {}
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "result": {
    "tools": [
      {
        "name": "get_weather",
        "description": "Get the current weather for a location",
        "inputSchema": {
          "type": "object",
          "properties": {
            "location": {
              "type": "string",
              "description": "City name"
            }
          },
          "required": ["location"]
        }
      }
    ]
  }
}
```

#### 2. `tools/call` - Execute a Tool

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": "2",
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": {
      "location": "Tokyo"
    }
  }
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "2",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"location\": \"Tokyo\", \"temperature\": 22, \"condition\": \"Sunny\"}"
      }
    ],
    "isError": false
  }
}
```

#### 3. `ping` - Health Check

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": "3",
  "method": "ping",
  "params": {}
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "3",
  "result": {
    "status": "pong"
  }
}
```

### What Happens Behind the Scenes

```
MCP Client sends request
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 1. Backend receives JSON-RPC request                     │
│  • Validates JSON-RPC 2.0 format                         │
│  • Extracts method and params                             │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 2. Route to appropriate handler                           │
│  • tools/list → _handle_tools_list()                     │
│  • tools/call → _handle_tools_call()                     │
│  • ping → _handle_ping()                                  │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 3. Execute requested operation                            │
│  • List tools: return tool definitions                   │
│  • Call tool: execute and return result                   │
│  • Ping: return pong                                     │
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Return JSON-RPC response                              │
│  • Single JSON response (not streaming)                   │
│  • Contains result or error                               │
└─────────────────────────────────────────────────────────┘
```

### Code Flow

```python
# backend/app/main.py

@app.post("/api/mcp")
async def mcp_endpoint(request: Request):
    # 1. Parse JSON-RPC request
    jsonrpc_request = await SSETransport.parse_request(request)

    # 2. Route to appropriate handler
    response = await mcp_server.handle_request(jsonrpc_request)

    # 3. Return JSON response
    return response.model_dump()
```

### When to Use

✅ **Use `/api/mcp` when:**
- Building an MCP client (like Claude Desktop)
- Need direct tool access
- Implementing MCP protocol
- Testing individual tools
- Want manual control

❌ **Don't use `/api/mcp` when:**
- Building a chat UI (use `/api/chat` instead)
- You want automatic LLM handling
- You want streaming responses

---

## Visual Diagrams

### Side-by-Side Comparison

```
┌─────────────────────────────────────────────────────────────────────┐
│                       API ENDPOINT COMPARISON                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ╔═════════════════════════════════╦═════════════════════════════════╗│
│  ║         /api/chat              ║         /api/mcp               ║│
│  ╠═══════════════════════════════════╬═════════════════════════════════╣│
│  ║                               ║                               ║│
│  ║  PURPOSE:                     ║  PURPOSE:                     ║│
│  ║  • Chat with AI                ║  • Direct tool access          ║│
│  ║  • Simple interface            ║  • MCP protocol implementation  ║│
│  ║                               ║                               ║│
│  ║  REQUEST FORMAT:               ║  REQUEST FORMAT:               ║│
│  ║  {                             ║  {                             ║│
│  ║    "message": "Hello",         ║    "jsonrpc": "2.0",          ║│
│  ║    "conversation_history": []   ║    "id": "1",                 ║│
│  ║  }                             ║    "method": "tools/list",   ║│
│  ║                               ║    "params": {}               ║│
│  ║                               ║  }                             ║│
│  ║  RESPONSE: SSE Stream           ║  RESPONSE: JSON (single)       ║│
│  ║  • Real-time text chunks        ║  • One complete response       ║│
│  ║  • Word-by-word streaming       ║  • No streaming                ║│
│  ║                               ║                               ║│
│  ║  PROCESSING:                   ║  PROCESSING:                   ║│
│  ║  • Automatic                    ║  • Manual                       ║│
│  ║  • LLM + Tools handled         ║  • You control everything      ║│
│  ║  • No user decisions needed     ║  • You decide what to call      ║│
│  ║                               ║                               ║│
│  ║  USE CASES:                    ║  USE CASES:                    ║│
│  ║  ✅ Web chat UI                ║  ✅ MCP clients (Claude, Cursor)║│
│  ║  ✅ Chat applications          ║  ✅ Tool testing               ║│
│  ║  ✅ Streaming responses        ║  ✅ Direct integration          ║│
│  ║                               ║                               ║│
│  ║  COMPLEXITY: LOW (Easy)        ║  COMPLEXITY: HIGH (Advanced)    ║│
│  ║  CONTROL: LOW (Automatic)       ║  CONTROL: HIGH (Manual)        ║│
│  ║                               ║                               ║│
│  ╚═════════════════════════════════╩═════════════════════════════════╝│
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Request Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                    REQUEST FLOW: /api/chat                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Browser ──POST /api/chat───▶ Backend                            │
│     {                              │                                │
│       "message": "Weather?"       │                                │
│     }                              │                                │
│                                    ▼                                │
│                          ┌──────────────────┐                        │
│                          │  Chat Endpoint  │                        │
│                          │                 │                        │
│                          │  1. Receive     │                        │
│                          │  2. Call LLM    │                        │
│                          │  3. Get Tools   │                        │
│                          │  4. Exec Tools  │                        │
│                          │  5. Stream      │                        │
│                          └──────────────────┘                        │
│                                    │                                │
│                                    ▼                                │
│                          SSE Stream (Text Chunks)                 │
│                                    │                                │
│                                    ▼                                │
│                          Browser displays in real-time            │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    REQUEST FLOW: /api/mcp                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  MCP Client ──POST /api/mcp───▶ Backend                            │
│     {                               │                                │
│       "jsonrpc": "2.0",            │                                │
│       "method": "tools/call",      │                                │
│       "params": {...}              │                                │
│     }                               │                                │
│                                     ▼                                │
│                          ┌──────────────────┐                        │
│                          │  MCP Endpoint   │                        │
│                          │                 │                        │
│                          │  1. Parse JSON  │                        │
│                          │  2. Route       │                        │
│                          │  3. Execute     │                        │
│                          │  4. Return JSON │                        │
│                          └──────────────────┘                        │
│                                     │                                │
│                                     ▼                                │
│                          Single JSON Response                     │
│                                     │                                │
│                                     ▼                                │
│                          MCP Client processes result               │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Using with Claude Desktop

### What is Claude Desktop?

**Claude Desktop** is Anthropic's desktop application that can connect to MCP servers. When connected, Claude gains access to your tools!

### Why Connect Claude Desktop?

When you connect Claude Desktop to your MCP server:
- ✅ Claude can use your tools (get_weather, calculate_loan, etc.)
- ✅ Claude can see real data (not mock data if you connect to real APIs)
- ✅ Claude can help you build applications using your tools
- ✅ You can chat with Claude using your custom tools

### Architecture with Claude Desktop

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLAUDE DESKTOP                             │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                                                                │  │
│  │   Claude: "What's the weather in Tokyo?"                      │  │
│  │                                                                │  │
│  │   ┌────────────────────────────────────────────────────────┐   │  │
│  │   │ MCP Client:                                            │   │  │
│  │   │   • Sees available tools:                              │   │  │
│  │   │     - get_weather                                       │   │  │
│  │   │     - calculate_loan                                   │   │  │
│  │   │   • Decides which tool to use                          │   │  │
│  │   │   • Calls tool via /api/mcp                            │   │  │
│  │   └────────────────────────────────────────────────────────┘   │  │
│  │                                                                │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                                                              │  │
│  │                    YOUR MCP SERVER                             │  │
│  │                                                              │  │
│  │   POST /api/mcp                                               │  │
│  │   {                                                           │  │
│  │     "jsonrpc": "2.0",                                        │  │
│  │     "method": "tools/call",                                  │  │
│  │     "params": {                                              │  │
│  │       "name": "get_weather",                                  │  │
│  │       "arguments": {"location": "Tokyo"}                     │  │
│  │     }                                                        │  │
│  │   }                                                          │  │
│  │                                                              │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Setup Guide

#### Step 1: Start Your MCP Server

```bash
# Navigate to backend directory
cd backend

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Start the server
uvicorn app.main:app --reload
```

**Expected output:**
```
============================================================
🚀 MCP Chat Server Starting
============================================================
📍 Server: 0.0.0.0:8000
🌐 Frontend URL: http://localhost:5173
🤖 Model: openai/gpt-4o-mini
🔧 Available tools: 2
   - get_weather: Get the current weather for a location
   - calculate_home_loan: Calculate monthly home loan payment
============================================================
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

#### Step 2: Configure Claude Desktop

**Option A: Using Claude Desktop UI (Recommended)**

1. **Open Claude Desktop**
2. **Click on "Settings"** (gear icon in bottom left)
3. **Go to "MCP Servers"** section
4. **Click "+"** to add a new server
5. **Fill in the details:**

```
Name: My MCP Server
Transport: SSE (Server-Sent Events)
URL: http://localhost:8000/api/mcp
```

6. **Click "Save"**
7. **Restart Claude Desktop**

**Option B: Using Configuration File**

1. **Open Claude Desktop settings folder:**

   **Mac:** `~/Library/Application Support/Claude/`
   **Windows:** `%APPDATA%\Claude\`
   **Linux:** `~/.config/Claude/`

2. **Create or edit `claude_desktop_config.json`:**

```json
{
  "mcpServers": {
    "my-mcp-server": {
      "transport": "sse",
      "url": "http://localhost:8000/api/mcp",
      "timeout": 30000,
      "retries": 3
    }
  }
}
```

3. **Restart Claude Desktop**

#### Step 3: Verify Connection

1. **Open a new chat in Claude Desktop**
2. **Type:** "What tools do you have access to?"
3. **Claude should respond with something like:**

```
I have access to the following tools:

1. get_weather - Get the current weather for a location
   - Takes a location parameter (city name)
   - Returns weather information including temperature and conditions

2. calculate_home_loan - Calculate monthly home loan payment
   - Takes principal, interest rate, and loan term
   - Returns monthly payment amount

Would you like me to use any of these tools for you?
```

#### Step 4: Test with a Real Query

Now ask Claude to use a tool:

```
"What's the weather in Paris?"
```

**Behind the scenes, Claude will:**

```
1. Recognize it needs weather information
2. Decide to use the get_weather tool
3. Send JSON-RPC request to your server:
   POST http://localhost:8000/api/mcp
   {
     "jsonrpc": "2.0",
     "id": "1",
     "method": "tools/call",
     "params": {
       "name": "get_weather",
       "arguments": {"location": "Paris"}
     }
   }
4. Receive the response
5. Present the weather to you
```

### Troubleshooting Claude Desktop Connection

#### Issue 1: Server Not Running

**Symptom:** Claude shows "Could not connect to MCP server"

**Solution:**
```bash
# Check if server is running
curl http://localhost:8000/health

# Should return:
# {"status": "healthy"}
```

#### Issue 2: Wrong URL

**Symptom:** Connection refused

**Solution:**
- Make sure URL is `http://localhost:8000/api/mcp`
- NOT `http://localhost:8000/api/chat`
- Check for typos in the URL

#### Issue 3: CORS Issues

**Symptom:** Browser console shows CORS errors

**Solution:**
Your server is configured correctly for CORS. If you still have issues, check `backend/app/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        config.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

#### Issue 4: Tools Not Showing

**Symptom:** Claude connects but shows no tools

**Solution:**
1. Check server logs for errors
2. Manually test the endpoint:

```bash
curl -X POST http://localhost:8000/api/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "1",
    "method": "tools/list",
    "params": {}
  }'
```

Expected response:
```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "result": {
    "tools": [...]
  }
}
```

---

## Practical Examples

### Example 1: Simple Chat (Uses `/api/chat`)

**Frontend code:**
```javascript
const response = await fetch('http://localhost:8000/api/chat', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    message: "What's the weather in Tokyo?"
  })
});

// Read SSE stream
const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const {done, value} = await reader.read();
  if (done) break;

  const chunk = decoder.decode(value);
  console.log(chunk); // "The", " weather", " in", ...
}
```

### Example 2: Direct Tool Call (Uses `/api/mcp`)

**Using curl:**
```bash
curl -X POST http://localhost:8000/api/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "weather-001",
    "method": "tools/call",
    "params": {
      "name": "get_weather",
      "arguments": {
        "location": "London"
      }
    }
  }'
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": "weather-001",
  "result": {
    "content": [{
      "type": "text",
      "text": "{\"location\": \"London\", \"temperature\": 18, \"condition\": \"Cloudy\"}"
    }],
    "isError": false
  }
}
```

### Example 3: Using from Python

```python
import requests
import json

# List tools
response = requests.post('http://localhost:8000/api/mcp', json={
    "jsonrpc": "2.0",
    "id": "1",
    "method": "tools/list",
    "params": {}
})

print(response.json())

# Call a tool
response = requests.post('http://localhost:8000/api/mcp', json={
    "jsonrpc": "2.0",
    "id": "2",
    "method": "tools/call",
    "params": {
        "name": "get_weather",
        "arguments": {"location": "Tokyo"}
    }
})

result = response.json()
weather_data = json.loads(result['result']['content'][0]['text'])
print(f"Weather in Tokyo: {weather_data['temperature']}°C")
```

### Example 4: Claude Desktop Conversation

**You:** "What's the weather in Tokyo and Paris?"

**Claude:** "I'll check the weather in both cities for you."

**Behind the scenes (your server logs):**
```
📨 Received MCP JSON-RPC request
   Method: tools/call
   Request ID: call-123
   Params: {"name": "get_weather", "arguments": {"location": "Tokyo"}}
🔧 Executing tool: get_weather
   Arguments: {"location": "Tokyo"}
   ⚙️  Running get_weather...
   ✅ Tool executed successfully
   Result: {"location": "Tokyo", "temperature": 22, "condition": "Sunny"}

📨 Received MCP JSON-RPC request
   Method: tools/call
   Request ID: call-456
   Params: {"name": "get_weather", "arguments": {"location": "Paris"}}
🔧 Executing tool: get_weather
   Arguments: {"location": "Paris"}
   ⚙️  Running get_weather...
   ✅ Tool executed successfully
   Result: {"location": "Paris", "temperature": 18, "condition": "Cloudy"}
```

**Claude:** "The weather in Tokyo is 22°C and sunny, while Paris is 18°C and cloudy."

---

## Quick Reference Card

```
╔═══════════════════════════════════════════════════════════════════╗
║                    API ENDPOINT QUICK REFERENCE                     ║
╠═══════════════════════════════════════════════════════════════════╣
║                                                                    ║
║  /api/chat - HIGH-LEVEL CHAT ENDPOINT                              ║
║  ────────────────────────────────────────────────────────────────  ║
║  URL:          http://localhost:8000/api/chat                      ║
║  Method:       POST                                                   ║
║  Content-Type: application/json                                     ║
║  Request:      { "message": "Your text", "history": [] }          ║
║  Response:     SSE Stream (real-time text chunks)                   ║
║  Use Case:     Web chat UI, chat applications                       ║
║  Complexity:    Low (easy)                                           ║
║  Control:      Automatic (backend handles everything)               ║
║                                                                    ║
║  /api/mcp - LOW-LEVEL MCP PROTOCOL ENDPOINT                         ║
║  ────────────────────────────────────────────────────────────────  ║
║  URL:          http://localhost:8000/api/mcp                       ║
║  Method:       POST                                                   ║
║  Content-Type: application/json                                     ║
║  Request:      { "jsonrpc": "2.0", "id": "1", "method": "...",     ║
║                 "params": {...} }                                  ║
║  Response:     JSON (single response, not streaming)                ║
║  Use Case:     MCP clients (Claude Desktop, Cursor), tool testing    ║
║  Complexity:    High (requires MCP protocol knowledge)             ║
║  Control:      Manual (you control everything)                     ║
║                                                                    ║
║  SUPPORTED METHODS (for /api/mcp):                                  ║
║  ────────────────────────────────────────────────────────────────  ║
║  • tools/list  - List available tools                              ║
║  • tools/call  - Execute a specific tool                           ║
║  • ping        - Health check                                    ║
║                                                                    ║
╚═══════════════════════════════════════════════════════════════════╝
```

---

## Summary

| Aspect | `/api/chat` | `/api/mcp` |
|--------|-------------|------------|
| **Target User** | Chat UI developers | MCP client developers |
| **Abstraction** | High-level, simple | Low-level, detailed |
| **Response Type** | Streaming (real-time) | JSON (single) |
| **Tool Handling** | Automatic | Manual |
| **Best For** | Web apps, chat UI | Claude Desktop, integration |
| **Learning Curve** | Easy | Moderate |

**Remember:**
- Use **`/api/chat`** for your React chat frontend ✅
- Use **`/api/mcp`** for connecting Claude Desktop ✅

Both endpoints use the same underlying MCP server and tools - they just provide different levels of access!
