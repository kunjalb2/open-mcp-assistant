# MCP Chat Application

A full-stack chat application demonstrating Model Context Protocol (MCP) concepts using Streamable HTTP transport (SSE). Built with React (frontend) and Python FastAPI (backend), with OpenRouter as the LLM provider.

## Features

- **MCP Implementation**: JSON-RPC 2.0 over HTTP with SSE streaming
- **Tool Support**: Demonstrates MCP tool invocation with a Weather tool
- **Streaming Responses**: Real-time token streaming from the LLM
- **Modern UI**: Clean, responsive chat interface
- **OpenRouter Integration**: Uses OpenRouter API with configurable models

## Architecture

```
┌─────────────────┐     HTTP POST      ┌─────────────────────┐
│  React          │ ──────────────────>│   FastAPI Backend   │
│  Frontend       │   (user message)   │   (MCP Server)      │
│                 │<────────────────── │                     │
└─────────────────┘     SSE Stream     └─────────────────────┘
                                │
                    ┌───────────┼───────────┐
                    ▼           ▼           ▼
                ┌───────┐  ┌───────┐  ┌───────────┐
                │  MCP  │  │ Tools │  │   LLM    │
                │ Layer │  │ Layer │  │  Layer   │
                └───────┘  └───────┘  └───────────┘
```

## Project Structure

```
kunjal-mcp/
├── backend/              # Python FastAPI backend
│   ├── app/
│   │   ├── main.py       # FastAPI app entry point
│   │   ├── config.py     # Configuration management
│   │   ├── mcp/          # MCP implementation
│   │   ├── tools/        # Tool implementations
│   │   └── llm/          # LLM client (OpenRouter)
│   └── requirements.txt
├── frontend/             # React + Vite frontend
│   └── src/
│       ├── App.jsx       # Main app component
│       ├── components/   # React components
│       ├── hooks/        # Custom hooks
│       └── api/          # API client
└── README.md
```

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- OpenRouter API key ([Get one here](https://openrouter.ai/))

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and add your OPENROUTER_API_KEY

# Run the server
uvicorn app.main:app --reload
```

The backend will run on `http://localhost:8000`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will run on `http://localhost:5173`

## Environment Variables

Create a `.env` file in the `backend` directory:

```bash
# Required: Your OpenRouter API key
OPENROUTER_API_KEY=sk-or-your-key-here

# Optional: Frontend URL for CORS (default: http://localhost:5173)
FRONTEND_URL=http://localhost:5173

# Optional: Server settings
HOST=0.0.0.0
PORT=8000
RELOAD=true
```

## Usage

1. Start both the backend and frontend servers
2. Open your browser to `http://localhost:5173`
3. Start chatting!

### Try These Commands

- "What's the weather in Tokyo?" - Tests tool invocation
- "Tell me a short story" - Tests streaming response
- "Compare the weather in Paris and London" - Tests multiple tool calls

## API Endpoints

### `POST /api/chat`
Send a chat message and receive a streaming response.

**Request:**
```json
{
  "message": "What's the weather in Tokyo?",
  "conversation_history": []
}
```

**Response:** SSE stream of text chunks

### `GET /api/tools`
List available MCP tools.

**Response:**
```json
{
  "tools": [
    {
      "name": "get_weather",
      "description": "Get the current weather...",
      "inputSchema": {...}
    }
  ]
}
```

### `POST /api/mcp`
Direct MCP JSON-RPC endpoint.

**Supported Methods:**
- `tools/list` - List available tools
- `tools/call` - Execute a tool
- `ping` - Health check

## Development

### Adding New Tools

1. Create a new file in `backend/app/tools/`:
```python
from app.tools.base import BaseTool

class MyTool(BaseTool):
    @property
    def name(self) -> str:
        return "my_tool"

    @property
    def description(self) -> str:
        return "Description of my tool"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "param": {"type": "string"}
            },
            "required": ["param"]
        }

    async def execute(self, **kwargs):
        return {"result": "Tool executed"}
```

2. Register it in `app/mcp/server.py`:
```python
from app.tools.my_tool import MyTool

# In _register_default_tools:
self.register_tool(MyTool())
```

### Changing the LLM Model

Edit `backend/app/config.py`:
```python
DEFAULT_MODEL: str = "anthropic/claude-3-haiku"  # Or any OpenRouter model
```

## License

MIT
