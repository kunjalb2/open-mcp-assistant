# MCP Chat Application - Architecture Diagrams

This document contains visual diagrams showing the architecture and execution flow of the MCP Chat Application.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER BROWSER                                  │
│                     (React + Tailwind CSS)                          │
│                                                                       │
│  ┌──────────────┐  ┌───────────────┐  ┌─────────────────────┐     │
│  │ ChatInput    │  │ MessageList   │  │ ThemeToggle        │     │
│  │              │  │               │  │ (Dark/Light Mode)  │     │
│  │ • Textarea   │  │ • ChatMessage │  │                     │     │
│  │ • Send Btn   │  │ • Streaming   │  │ • Sun/Moon Icon    │     │
│  │ • Stop Btn   │  │ • Markdown    │  │ • Animated         │     │
│  └──────────────┘  └───────────────┘  └─────────────────────┘     │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    useMCPServer Hook                        │   │
│  │  • Manages chat state                                       │   │
│  │  • Calls backend API                                        │   │
│  │  • Handles streaming responses                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ HTTP POST /api/chat
                                │ (JSON message)
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        FASTAPI BACKEND                              │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                      FastAPI Routes                           │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ POST /api/chat                                         │  │   │
│  │  │   • Receives user message                            │  │   │
│  │  │   • Returns SSE stream                               │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ GET /api/tools                                        │  │   │
│  │  │   • Lists available MCP tools                       │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ POST /api/mcp                                         │  │   │
│  │  │   • Direct JSON-RPC 2.0 endpoint                     │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                │                                    │
│                                ▼                                    │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                     MCP Server Layer                         │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ Tool Registry                                         │  │   │
│  │  │  • get_weather (Mock weather data)                    │  │   │
│  │  │  • calculate_home_loan (EMI calculator)               │  │   │
│  │  │  • get_joke (Real API jokes)                          │  │   │
│  │  │  • search_flights (Flight search)                     │  │   │
│  │  │  • book_selected_flight (Booking + HITL)              │  │   │
│  │  │  • + custom tools                                    │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ Request Router (JSON-RPC 2.0)                        │  │   │
│  │  │  • tools/list                                        │  │   │
│  │  │  • tools/call                                        │  │   │
│  │  │  • ping                                              │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │ Chat Orchestrator                                     │  │   │
│  │  │  • process_chat_message()                            │  │   │
│  │  │  • Tool executor callback                            │  │   │
│  │  └──────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                │                                    │
│          ┌───────────────────────┼───────────────────────┐        │
│          ▼                       ▼                       ▼        │
│  ┌──────────────┐      ┌──────────────┐      ┌─────────────┐   │
│  │  Tool Layer  │      │   LLM Layer  │      │   Protocol   │   │
│  │              │      │              │      │              │   │
│  │ • Weather    │      │ • OpenRouter │      │ • JSON-RPC   │   │
│  │ • Loan Calc  │      │ • OpenAI SDK │      │ • MCP Spec   │   │
│  │ • BaseTool   │      │ • Streaming  │      │ • Error Codes │   │
│  │              │      │ • Function   │      │              │   │
│  │              │      │   Calling    │      │              │   │
│  └──────────────┘      └──────────────┘      └─────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ HTTPS API Call
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       OPENROUTER API                                │
│                    (LLM Aggregator)                                │
│                                                                       │
│  Available Models:                                                   │
│  • GPT-4, GPT-4o, GPT-4o-mini (OpenAI)                             │
│  • Claude 3.5 Sonnet, Opus (Anthropic)                             │
│  • Gemini Pro (Google)                                             │
│  • Llama 3, Mistral, + more                                        │
│                                                                       │
│  Features:                                                           │
│  • Unified API for all LLMs                                         │
│  • Function/Tool calling support                                    │
│  • Streaming responses                                             │
└─────────────────────────────────────────────────────────────────────┘
```

## Execution Flow Diagram

### Scenario: User asks "What's the weather in Tokyo?"

```
STEP 1: User Input
───────────────────
User types in browser: "What's the weather in Tokyo?"
                │
                ▼
┌──────────────────────────────────────────────────────────────┐
│ Frontend: ChatInput.jsx                                       │
│  • User presses Enter or clicks Send                          │
│  • useMCPServer.sendMessage() is called                      │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 2: Frontend API Call
──────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Frontend: mcpClient.sendMessage()                            │
│  • POST http://localhost:8000/api/chat                       │
│  • Body: { "message": "What's the weather in Tokyo?" }       │
│  • Headers: { "Content-Type": "application/json" }          │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 3: Backend Request Handler
──────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: FastAPI /api/chat endpoint                          │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 💬 New Chat Request                                │ │
│  │ LOG:    Message: "What's the weather in Tokyo?"        │ │
│  │ LOG:    History length: 0 messages                      │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Receives ChatMessage model                               │
│  • Calls mcp_server.process_chat_message()                 │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 4: MCP Server Processing
────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: MCPServer.process_chat_message()                   │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 🤖 MCP Server: Processing chat message            │ │
│  │ LOG:    Available tools: ['get_weather', ...]         │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Gets list of registered tools                           │
│  • Creates tool_executor callback function                 │
│  • Calls llm_client.chat_completion_with_tools()           │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 5: LLM Client - Initial Request
─────────────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: OpenRouterClient.chat_completion_with_tools()      │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: ================================================= │ │
│  │ LOG: 🤖 LLM Client: Starting chat_completion_with_tools│ │
│  │ LOG:    Model: openai/gpt-4o-mini                       │ │
│  │ LOG:    Messages: 1                                     │ │
│  │ LOG:    Tools available: 2                              │ │
│  │ LOG: ================================================= │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Formats tools as OpenAI function calls                  │
│  • Sends initial request to OpenRouter                      │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 📤 Step 1: Sending initial request to LLM         │ │
│  │ LOG:    User message: What's the weather in Tokyo?     │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 6: OpenRouter LLM Processing
───────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ OpenRouter API (LLM)                                          │
│  • Receives message + available tools                       │
│  • Analyzes: "User wants weather in Tokyo"                   │
│  • Decides: "I need to use get_weather tool"                │
│  • Returns response with tool_call                          │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 7: Tool Execution Decision
──────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: LLM Client receives response                        │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 🔧 Step 2: LLM requested tool execution          │ │
│  │ LOG:    Tool calls: 1                                  │ │
│  │ LOG: ⚙️  Step 3: Executing tools...                    │ │
│  │ LOG:    [1/1] Calling: get_weather                     │ │
│  │ LOG:       Arguments: {"location": "Tokyo"}            │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Calls tool_executor("get_weather", {location: "Tokyo"})  │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 8: Tool Execution
───────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: MCPServer.execute_tool()                            │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 🔧 Executing tool: get_weather                    │ │
│  │ LOG:    Arguments: {"location": "Tokyo"}               │ │
│  │ LOG:    ⚙️  Running get_weather...                      │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Finds WeatherTool in registry                            │
│  • Calls WeatherTool.execute(location="Tokyo")             │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Weather Tool Logic:                                    │ │
│  │  • Generate mock temperature (15-30°C)                 │ │
│  │  • Pick random condition (Sunny, Cloudy, etc.)        │ │
│  │  • Return structured result                            │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG:    ✅ Tool executed successfully                  │ │
│  │ LOG:    Result: {                                      │ │
│  │ LOG:      "location": "Tokyo",                         │ │
│  │ LOG:      "temperature": 22,                            │ │
│  │ LOG:      "condition": "Sunny",                         │ │
│  │ LOG:      "humidity": 60                                │ │
│  │ LOG:    }                                              │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 9: Send Tool Result Back to LLM
───────────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: LLM Client                                        │
│  • Appends tool result to messages array                    │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG: 📤 Step 4: Sending tool results back to LLM       │ │
│  │ LOG: 📡 Step 5: Streaming final response...            │ │
│  └────────────────────────────────────────────────────────┘ │
│  • Sends message with tool result to OpenRouter           │
│  • Requests streaming final response                       │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 10: OpenRouter Generates Response
────────────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ OpenRouter API (LLM)                                          │
│  • Receives: Tool result + original user message            │
│  • Generates: "The weather in Tokyo is 22°C and sunny..."   │
│  • Streams response token by token                          │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 11: Stream Response to Frontend
─────────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Backend: FastAPI StreamingResponse                          │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ LOG:    📦 Streamed 10 chunks (45 chars)               │ │
│  │ LOG:    📦 Streamed 20 chunks (95 chars)               │ │
│  │ LOG: ✅ Stream complete                                 │ │
│  │ LOG:    Total chunks: 25                                │ │
│  │ LOG:    Total characters: 120                           │
│  └────────────────────────────────────────────────────────┘ │
│  • Yields each chunk via SSE                                │
│  • Each chunk sent as it arrives from LLM                  │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 12: Frontend Receives Stream
──────────────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Frontend: useMCPServer Hook                                  │
│  • Reads SSE stream via response.body.getReader()            │
│  • Accumulates chunks in currentStreamingContent             │
│  • Updates UI in real-time                                   │
│  • When complete, adds to messages array                    │
└──────────────────────────────────────────────────────────────┘
                │
                ▼
STEP 13: Display to User
────────────────────
┌──────────────────────────────────────────────────────────────┐
│ Frontend: MessageList + ChatMessage                          │
│  • StreamingText component shows cursor while streaming      │
│  • Markdown rendered as it arrives                           │
│  • Final message added to conversation history               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ User Interface:                                         │ │
│  │  ┌─────────────────────────────────────────────────┐   │ │
│  │  │ You: What's the weather in Tokyo?                │   │ │
│  │  ├─────────────────────────────────────────────────┤   │ │
│  │  │ MCP Assistant: The weather in Tokyo is 22°C...   │   │ │
│  │  └─────────────────────────────────────────────────┘   │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

## Component Interaction Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                        FRONTEND LAYER                            │
│                                                                  │
│  ┌────────────┐     ┌─────────────┐     ┌─────────────────┐    │
│  │  App.jsx   │────▶│ThemeProvider│────▶│   App Component │    │
│  │            │     │             │     │                 │    │
│  │  • Entry   │     │ next-themes │     │ • Dark/Light   │    │
│  │    point   │     │             │     │ • Header       │    │
│  └────────────┘     └─────────────┘     │ • Error Banner  │    │
│                                         │ • Main Content  │    │
│                                         └─────────────────┘    │
│                                                   │            │
│                                                   ▼            │
│  ┌──────────────┐     ┌───────────────┐     ┌─────────────────┐  │
│  │ThemeToggle   │     │ useMCPServer   │     │   ChatInput     │  │
│  │              │     │  (Custom Hook) │     │                 │  │
│  │  • Sun/Moon  │     │               │     │  • Textarea     │  │
│  │  • Animated  │     │  • State mgmt  │     │  • Send Button  │  │
│  │  • Icon      │     │  • API calls   │     │  • Stop Button  │  │
│  └──────────────┘     └───────────────┘     └─────────────────┘  │
│         │                    │                      │            │
│         │                    ▼                      ▼            │
│         │          ┌───────────────┐     ┌─────────────────┐     │
│         │          │  MessageList  │◀────│  ChatMessage   │     │
│         │          │               │     │                 │     │
│         │          │  • Scrollable │     │  • User/Assist  │     │
│         │          │  • Auto-scroll│     │  • Markdown     │     │
│         │          │  • Container  │     │  • Streaming    │     │
│         │          └───────────────┘     │  • Glass effect │     │
│         │                                  └─────────────────┘     │
│         │                                                                  │
│         └──────────────────────────────────────────────────────────┘
                                  │
                                  │ MCPClient.sendMessage()
                                  │ POST /api/chat
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│                        BACKEND LAYER                             │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    FastAPI Application                      │ │
│  │  ┌────────────────────────────────────────────────────────┐ │ │
│  │  │  POST /api/chat                                        │ │ │
│  │  │    • Receives ChatMessage model                       │ │ │
│  │  │    • Returns StreamingResponse with SSE               │ │ │
│  │  └────────────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                             │                                    │
│                             ▼                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                      MCP Server                              │ │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  │ │
│  │  │ Tool Registry │  │ Request Router│  │ Orchestrator  │  │ │
│  │  │               │  │               │  │               │  │ │
│  │  │ • get_weather      │  │ • tools/list  │  │ • process_msg │  │ │
│  │  │ • calculate_home_loan │  │ • tools/call  │  │ • tool_exec   │  │ │
│  │  │ • get_joke         │  │ • ping        │  │               │  │ │
│  │  │ • search_flights   │  │               │  │               │  │ │
│  │  │ • book_flight      │  │               │  │               │  │ │
│  │  │ • + more           │  │               │  │               │  │ │
│  │  └───────────────┘  └───────────────┘  └───────────────┘  │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                             │                                    │
│          ┌────────────────────┼────────────────────┐            │
│          ▼                    ▼                    ▼            │
│  ┌─────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │WeatherTool  │    │LoanCalculator│    │  + Your Tool │      │
│  │JokeTool     │    │FlightSearch  │    │  FlightBook  │      │
│  │             │    │              │    │              │      │
│  │• name       │    │• name         │    │• name        │      │
│  │• description│    │• description  │    │• description │      │
│  │• schema     │    │• schema       │    │• schema      │      │
│  │• execute()  │    │• execute()    │    │• execute()   │      │
│  └─────────────┘    └──────────────┘    └──────────────┘      │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                   LLM Client (OpenRouter)                   │ │
│  │  ┌────────────────────────────────────────────────────────┐ │ │
│  │  │  chat_completion_with_tools()                         │ │ │
│  │  │    • Formats tools as function calls                 │ │ │
│  │  │    • Handles tool execution                          │ │ │
│  │  │    • Streams final response                         │ │ │
│  │  └────────────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

## Data Flow Diagram

```
USER MESSAGE: "What's the weather in Tokyo?"

     ┌─────────────────────────────────────────────────────┐
     │ 1. Frontend Request                                 │
     │    POST /api/chat                                   │
     │    {                                                │
     │      "message": "What's the weather in Tokyo?",      │
     │      "conversation_history": null                   │
     │    }                                                │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 2. MCP Server Processing                            │
     │    messages = [                                     │
     │      {role: "user", content: "..." }                 │
     │    ]                                                │
     │    tools = [get_weather, calculate_loan]            │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 3. LLM Client Initial Request                       │
     │    POST openrouter.ai/api/v1/chat/completions     │
     │    {                                                │
     │      "model": "openai/gpt-4o-mini",                  │
     │      "messages": [...],                              │
     │      "tools": [                                      │
     │        {                                             │
     │          "type": "function",                         │
     │          "function": {                               │
     │            "name": "get_weather",                     │
     │            "description": "...",                      │
     │            "parameters": {                           │
     │              "type": "object",                        │
     │              "properties": {                         │
     │                "location": {"type": "string"}        │
     │              }                                        │
     │            }                                          │
     │          }                                            │
     │        }                                              │
     │      ]                                                │
     │    }                                                │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 4. LLM Response (Tool Call)                         │
     │    {                                                │
     │      "choices": [{                                   │
     │        "message": {                                  │
     │          "tool_calls": [{                            │
     │            "id": "call_123",                         │
     │            "function": {                             │
     │              "name": "get_weather",                    │
     │              "arguments": '{"location": "Tokyo"}'   │
     │            }                                          │
     │          }]                                           │
     │        }                                              │
     │      }]                                               │
     │    }                                                │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 5. Tool Execution                                   │
     │    WeatherTool.execute(location="Tokyo")             │
     │    → Returns: {                                     │
     │         "location": "Tokyo",                         │
     │         "temperature": 22,                           │
     │         "condition": "Sunny",                         │
     │         "humidity": 60                               │
     │       }                                              │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 6. Send Tool Result to LLM                           │
     │    POST openrouter.ai/api/v1/chat/completions     │
     │    {                                                │
     │      "model": "openai/gpt-4o-mini",                  │
     │      "messages": [                                   │
     │        {role: "user", ...},                          │
     │        {role: "assistant", tool_calls: [...]},       │
     │        {                                             │
     │          "role": "tool",                             │
     │          "tool_call_id": "call_123",                 │
     │          "content": '{"result": {...}}'              │
     │        }                                              │
     │      ],                                               │
     │      "stream": true                                  │
     │    }                                                │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 7. Streaming Response                                │
     │    SSE Chunks:                                      │
     │    "The"                                           │
     │    " weather"                                       │
     │    " in"                                            │
     │    " Tokyo"                                         │
     │    " is"                                            │
     │    " 22°C"                                          │
     │    " and"                                           │
     │    " sunny"                                         │
     │    ...                                             │
     └─────────────────────────────────────────────────────┘
                              │
                              ▼
     ┌─────────────────────────────────────────────────────┐
     │ 8. Frontend Display                                 │
     │    ChatMessage renders:                              │
     │    "The weather in Tokyo is 22°C and sunny..."      │
     └─────────────────────────────────────────────────────┘
```

## Component Class Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND CLASSES                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ App.jsx                                                  │    │
│  │  • useMCPServer() hook                                  │    │
│  │  • Manages error state                                   │    │
│  │  • Renders layout                                        │    │
│  └────────────────────────────────────────────────────────┘    │
│                        ▲                                       │
│                        │ uses                                 │
│  ┌───────────────────────┼───────────────────────┐            │
│  │                       │                       │            │
│  ▼                       ▼                       ▼            │
│  ┌────────────┐    ┌─────────────┐    ┌─────────────┐         │
│  │ThemeProvider│    │ThemeToggle  │    │ ChatInput   │         │
│  │ (next-themes│    │             │    │             │         │
│  │  provider) │    │• Sun/Moon  │    │• Textarea   │         │
│  └────────────┘    │• Animated  │    │• Send/Stop  │         │
│                   └─────────────┘    └─────────────┘         │
│                                                           │        │
│  ┌─────────────────────────────────────────────────────┐   │        │
│  │ useMCPServer (Custom Hook)                            │   │        │
│  │  • messages: Array<{role, content}>                  │   │        │
│  │  • isStreaming: boolean                                │   │        │
│  │  • currentStreamingContent: string                    │   │        │
│  │  • error: string | null                                │   │        │
│  │  • sendMessage(message)                                │   │        │
│  │  • clearMessages()                                      │   │        │
│  └─────────────────────────────────────────────────────┘   │        │
│                        ▲ uses                                │        │
│                        │                                     │        │
│  ┌───────────────────────┴───────────────────────┐            │
│  │                       │                       │            │
│  ▼                       ▼                       ▼            │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐       │
│  │MessageList  │    │ ChatMessage │    │StreamingText│       │
│  │             │    │             │    │             │       │
│  │• Scrollable │    │• User/Assist │    │• Cursor     │       │
│  │• Auto-scroll│    │• Markdown   │    │• Inline     │       │
│  │• Container  │    │• Glassmorphism│  │• Animation  │       │
│  └─────────────┘    └─────────────┘    └─────────────┘       │
│                                                                  │
│  ┌────────────────────────────────────────────────────┐    │
│  │ MCPClient (API Client)                                │    │
│  │  • sendMessage(message, onChunk)                      │    │
│  │  • getTools()                                          │    │
│  │  • healthCheck()                                       │    │
│  └────────────────────────────────────────────────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        BACKEND CLASSES                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌────────────────────────────────────────────────────┐        │
│  │ FastAPI: main.py                                     │        │
│  │  • app: FastAPI                                       │        │
│  │  • lifespan(): Startup/shutdown                      │        │
│  │  • chat_endpoint(): POST /api/chat                    │        │
│  │  • list_tools(): GET /api/tools                       │        │
│  │  • mcp_endpoint(): POST /api/mcp                      │        │
│  └────────────────────────────────────────────────────┘        │
│                        ▲                                         │
│                        │ uses                                    │
│  ┌───────────────────────┴───────────────────────┐              │
│  │                       │                       │              │
│  ▼                       ▼                       ▼              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐       │
│  │ MCPServer   │    │OpenRouter   │    │ BaseTool    │       │
│  │             │    │Client       │    │             │       │
│  │• _tools: {} │    │• client     │    │• name (prop)│       │
│  │• register() │    │• chat_*()   │    │• desc (prop)│       │
│  │• get_tools()│    │• _format()  │    │• schema(prop)│      │
│  │• execute()  │    │             │    │• execute()  │       │
│  │• handle_*() │    │             │    │             │       │
│  │• process_*()│    │             │    │             │       │
│  └─────────────┘    └─────────────┘    └─────────────┘       │
│         ▲                                         ▲           │
│         │                                         │           │
│         └───────────────────┬─────────────────────┘           │
│                             │                                │
│                             ▼                                │
│                  ┌──────────────────────┐                     │
│                  │  Concrete Tools     │                     │
│                  │                     │                     │
│                  ┌────────────────┐    │                    │
│                  │  WeatherTool   │    │                    │
│                  │  LoanCalculator│    │                    │
│                  │  JokeTool      │    │                    │
│                  │  FlightSearch  │    │                    │
│                  │  FlightBooking │    │                    │
│                  │  + Your Tools   │    │                    │
│                  └────────────────┘    │                    │
│                  └──────────────────────┘                     │
│                                                                  │
│  ┌────────────────────────────────────────────────────┐        │
│  │ Pydantic Models (protocol.py)                        │        │
│  │  • JSONRPCRequest                                     │        │
│  │  • JSONRPCResponse                                    │        │
│  │  • JSONRPCError                                       │        │
│  │  • MCPTool                                            │        │
│  │  • MCPErrorCode (enum)                                │        │
│  └────────────────────────────────────────────────────┘        │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Human-in-the-Loop (HITL) Architecture

### HITL System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                      HITL APPROVAL SYSTEM                           │
│                                                                       │
│  When a tool requires human approval, the system follows this flow:  │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │ 1. APPROVAL REQUEST CREATED                                     │ │
│  │  • Tool has requires_approval = True                            │ │
│  │  • ApprovalStore creates ApprovalRequest                        │ │
│  │  • Status: "pending"                                            │ │
│  │  • Expires: 5 minutes from creation                             │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                │                                    │
│                                ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │ 2. FRONTEND NOTIFICATION                                        │ │
│  │  • Backend streams: "🔔 Human Approval Required"              │ │
│  │  • Frontend detects marker in SSE stream                        │ │
│  │  • Starts polling GET /api/approvals/pending                   │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                │                                    │
│                                ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │ 3. APPROVAL POPUP DISPLAYED                                     │ │
│  │  • ApprovalPopup component appears                              │ │
│  │  • Shows: tool name, arguments, description                    │ │
│  │  • User sees Approve/Deny buttons                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                │                                    │
│                ┌─────────────────┴─────────────────┐                  │
│                │ User decides                     │                  │
│                ▼                                   ▼                  │
│  ┌───────────────────────┐         ┌───────────────────────┐         │
│  │ 4. USER APPROVES       │         │ 5. USER DENIES         │         │
│  │                       │         │                       │         │
│  │ POST /api/approve     │         │ POST /api/approve     │         │
│  │ { request_id,        │         │ { request_id,        │         │
│  │   approved: true }   │         │   approved: false }  │         │
│  │                       │         │                       │         │
│  │ Status → "approved"  │         │ Status → "denied"    │         │
│  └───────────────────────┘         └───────────────────────┘         │
│                │                                   │                    │
│                ▼                                   ▼                    │
│  ┌───────────────────────┐         ┌───────────────────────┐         │
│  │ 6. EXECUTE TOOL       │         │ 7. SKIP TOOL          │         │
│  │                       │         │                       │         │
│  │ • Tool runs normally  │         │ • Tool NOT executed   │         │
│  │ • Result returned     │         │ • Error sent to LLM   │         │
│  │ • Status → "completed"│         │ • Status → "completed" │         │
│  └───────────────────────┘         └───────────────────────┘         │
│                │                                   │                    │
│                └─────────────────┬─────────────────┘                    │
│                                  ▼                                     │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │ 8. RESUME CHAT FLOW                                             │ │
│  │  • LLM receives tool result (or error)                         │ │
│  │  • Final response streamed to frontend                         │ │
│  │  • Approval request marked as completed                         │ │
│  └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### HITL Component Integration

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         HITL COMPONENTS                                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  BACKEND LAYER                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  app/approval.py (NEW)                                          │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ ApprovalRequest (Pydantic Model)                         │   │   │
│  │  │  • request_id: str                                       │   │   │
│  │  │  • tool_name: str                                        │   │   │
│  │  │  • tool_id: str                                          │   │   │
│  │  │  • arguments: dict                                       │   │   │
│  │  │  • tool_description: str                                 │   │   │
│  │  │  • status: str (pending|approved|denied|expired|completed)│  │   │
│  │  │  • created_at: datetime                                   │   │   │
│  │  │  • expires_at: datetime                                   │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ ApprovalStore (Singleton)                                │   │   │
│  │  │  • _approvals: Dict[str, ApprovalRequest]                │   │   │
│  │  │  • create_request() → ApprovalRequest                    │   │   │
│  │  │  • get_request(request_id) → ApprovalRequest?            │   │   │
│  │  │  • approve_request(request_id) → bool                    │   │   │
│  │  │  • deny_request(request_id) → bool                       │   │   │
│  │  │  • get_all_pending() → List[ApprovalRequest]             │   │   │
│  │  │  • cleanup() → int                                       │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Updated: app/tools/base.py                                   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ class BaseTool(ABC):                                     │   │   │
│  │  │  • name (property)                                       │   │   │
│  │  │  • description (property)                                │   │   │
│  │  │  • input_schema (property)                               │   │   │
│  │  │  • requires_approval (property) → bool = False  ← NEW   │   │   │
│  │  │  • execute(**kwargs) (async method)                     │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Updated: app/llm/openrouter_client.py                        │   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ async def chat_completion_with_tools(...):               │   │   │
│  │  │  • Check tool.requiresApproval                           │   │   │
│  │  │  • Create approval requests if needed                    │   │   │
│  │  │  • Stream approval notification to frontend               │   │   │
│  │  │  • Poll for approval status (2s interval, 5min timeout)   │   │   │
│  │  │  • Execute only approved tools                           │   │   │
│  │  │  • Handle denied/expired tools gracefully                │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Updated: app/main.py                                         │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ NEW ENDPOINTS:                                          │   │   │
│  │  │  • GET /api/approvals/pending                            │   │   │
│  │  │  • POST /api/approve                                     │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  FRONTEND LAYER                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  src/api/approvalsClient.js (NEW)                             │   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ class ApprovalsClient:                                  │   │   │
│  │  │  • getPendingApprovals() → Promise<approvals>            │   │   │
│  │  │  • sendApproval({request_id, approved}) → Promise<result>│   │   │
│  │  │  • approve(requestId) → Promise<result>                  │   │   │
│  │  │  • deny(requestId) → Promise<result>                     │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  src/components/ApprovalPopup.jsx (NEW)                       │   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ export function ApprovalPopup({approvals, onComplete})   │   │   │
│  │  │  • Displays modal with approval requests                  │   │   │
│  │  │  • Shows tool name, arguments (formatted JSON)            │   │   │
│  │  │  • Approve/Deny buttons for each request                 │   │   │
│  │  │  • Status indicators (approved/denied/error)              │   │   │
│  │  │  • Auto-closes after all requests processed              │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Updated: src/hooks/useMCPServer.js                           │   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ • pendingApprovals: Array<approval>                      │   │   │
│  │  │ • approvalsNeeded: boolean                                │   │   │
│  │  │ • handleApprovalComplete()                                │   │   │
│  │  │ • startApprovalCheck() (polling every 2s)                 │   │   │
│  │  │ • stopApprovalCheck()                                     │   │   │
│  │  │ • checkPendingApprovals()                                 │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│                              ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Updated: src/App.jsx                                         │   │   │
│  │  ┌─────────────────────────────────────────────────────────┐   │   │
│  │  │ • Import ApprovalPopup                                    │   │   │
│  │  │ • Destructure pendingApprovals, approvalsNeeded            │   │   │
│  │  │ • Render <ApprovalPopup> when approvalsNeeded              │   │   │
│  │  └─────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### HITL State Transitions

```
                    ┌─────────────────────┐
                    │   APPROVAL STORE    │
                    │   (In-Memory)       │
                    └─────────────────────┘
                                │
                                ▼
                    ┌─────────────────────┐
                    │   create_request()  │
                    │   Status: pending   │◄──────┐
                    └─────────────────────┘       │
                                │                 │
                ┌───────────────┼───────────────┐│
                │               │               ││
                ▼               ▼               ││
    ┌───────────────┐   ┌───────────────┐       ││
    │ User Approve │   │   User Deny   │       ││
    │   /api/approve│   │   /api/approve│       ││
    │ approved:true │   │ approved:false│       ││
    └───────────────┘   └───────────────┘       ││
                │               │               ││
                ▼               ▼               ││
    ┌───────────────┐   ┌───────────────┐       ││
    │ Status:       │   │ Status:       │       ││
    │ approved      │   │ denied        │       ││
    │ approved_at   │   │ denied_at     │       ││
    └───────────────┘   └───────────────┘       ││
                │               │               ││
                └───────────────┼───────────────┘│
                                ▼               │
                    ┌─────────────────────┐       │
                    │ execute_tool()       │       │
                    │ (if approved)        │       │
                    └─────────────────────┘       │
                                │               │
                                ▼               │
                    ┌─────────────────────┐       │
                    │ Status: completed    │       │
                    │ complete_request()   │───────┘
                    └─────────────────────┘

                    ┌─────────────────────┐
                    │   TIMEOUT EXPIRY    │
                    │   (5 minutes)       │
                    └─────────────────────┘
                                │
                                ▼
                    ┌─────────────────────┐
                    │ Status: expired      │
                    │ (Auto-cleanup)       │
                    └─────────────────────┘
```
