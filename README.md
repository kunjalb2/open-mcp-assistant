# MCP Chat Application

A full-stack chat application demonstrating Model Context Protocol (MCP) concepts using Streamable HTTP transport (SSE). Built with React (frontend) and Python FastAPI (backend), with OpenRouter as the LLM provider.

## Features

- **MCP Implementation**: JSON-RPC 2.0 over HTTP with SSE streaming
- **Tool Support**: Multiple tools demonstrating MCP capabilities
  - **Weather Tool**: Get current weather for any location (mock data)
  - **Home Loan Calculator**: Calculate monthly EMI payments
  - **Joke Tool**: Fetch jokes from a real API with category filtering
  - **Flight Search**: Search flights between 15 Indian cities with realistic data
  - **Flight Booking**: Book flights with human-in-the-loop approval (HITL)
- **Streaming Responses**: Real-time token streaming from the LLM
- **Modern UI**: Clean, responsive chat interface with dark/light mode
- **Human-in-the-Loop**: Approval system for sensitive operations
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
- "Tell me a programming joke" - Tests real API integration (Joke Tool)
- "Search flights from Mumbai to Delhi tomorrow" - Tests flight search tool
- "Book the first flight" - Tests HITL approval flow
- "Calculate home loan EMI for 50 lakhs at 8.5% for 20 years" - Tests calculator tool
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
      "inputSchema": {...},
      "requiresApproval": false
    },
    {
      "name": "calculate_home_loan",
      "description": "Calculate monthly home loan payment...",
      "inputSchema": {...},
      "requiresApproval": false
    },
    {
      "name": "get_joke",
      "description": "Fetch a random joke...",
      "inputSchema": {...},
      "requiresApproval": false
    },
    {
      "name": "search_flights",
      "description": "Search for available flights...",
      "inputSchema": {...},
      "requiresApproval": false
    },
    {
      "name": "book_selected_flight",
      "description": "Book a specific flight...",
      "inputSchema": {...},
      "requiresApproval": true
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

**Available Tools:**
- `get_weather` - Get current weather for a location (mock data)
- `calculate_home_loan` - Calculate monthly home loan EMI
- `get_joke` - Fetch jokes by category (Programming, Dark, Pun, etc.)
- `search_flights` - Search flights between cities
- `book_selected_flight` - Book a flight (requires approval)
- `send_email` - Send email (requires approval, mock)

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
