"""OpenRouter LLM client for MCP chat application."""
import os
import logging
from typing import Any, AsyncGenerator, Optional
from openai import AsyncOpenAI

from app.config import config
from app.mcp.protocol import MCPTool, MCPToolCall

# Configure logger
logger = logging.getLogger(__name__)


class OpenRouterClient:
    """Client for OpenRouter API using OpenAI SDK."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """Initialize OpenRouter client.

        Args:
            api_key: OpenRouter API key
            base_url: Base URL for API
            model: Default model to use
        """
        self.api_key = api_key or config.OPENROUTER_API_KEY
        self.base_url = base_url or config.OPENROUTER_BASE_URL
        self.model = model or config.DEFAULT_MODEL

        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

        logger.info(f"🤖 OpenRouter Client initialized")
        logger.debug(f"   Model: {self.model}")
        logger.debug(f"   Base URL: {self.base_url}")

    def _format_tools(self, tools: list[MCPTool]) -> list[dict[str, Any]]:
        """Format MCP tools for OpenAI API.

        Args:
            tools: List of MCP tools

        Returns:
            List of formatted tool definitions
        """
        logger.debug(f"   🔧 Formatting {len(tools)} tools for OpenAI API")
        formatted = []
        for tool in tools:
            formatted.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema,
                }
            })
            logger.debug(f"      - {tool.name}: {tool.description}")
        return formatted

    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        tools: list[MCPTool],
    ) -> dict[str, Any]:
        """Get a chat completion (non-streaming).

        Args:
            messages: Conversation messages
            tools: Available tools

        Returns:
            Completion response
        """
        logger.info("📨 Requesting chat completion (non-streaming)")
        logger.debug(f"   Messages: {len(messages)}")
        logger.debug(f"   Tools: {len(tools)}")

        formatted_tools = self._format_tools(tools)

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=formatted_tools if formatted_tools else None,
        )

        logger.info("✅ Chat completion received")
        return response.model_dump()

    async def chat_completion_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[MCPTool],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Get a streaming chat completion.

        Args:
            messages: Conversation messages
            tools: Available tools

        Yields:
            Response chunks
        """
        logger.info("📨 Requesting chat completion (streaming)")
        logger.debug(f"   Messages: {len(messages)}")
        logger.debug(f"   Tools: {len(tools)}")

        formatted_tools = self._format_tools(tools)

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=formatted_tools if formatted_tools else None,
            stream=True,
        )

        chunk_count = 0
        async for chunk in stream:
            chunk_count += 1
            if chunk_count % 10 == 0:
                logger.debug(f"   📦 Received {chunk_count} chunks")
            yield chunk.model_dump()

        logger.info(f"✅ Stream complete. Total chunks: {chunk_count}")

    async def chat_completion_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[MCPTool],
        tool_executor: callable,
    ) -> AsyncGenerator[str, None]:
        """Get chat completion with automatic tool execution.

        This handles the full flow:
        1. Send message to LLM
        2. If tool calls are made, execute them
        3. Send tool results back
        4. Stream final response

        Args:
            messages: Conversation messages
            tools: Available tools
            tool_executor: Async function to execute tool calls

        Yields:
            Response content chunks
        """
        logger.info("=" * 60)
        logger.info("🤖 LLM Client: Starting chat_completion_with_tools")
        logger.info(f"   Model: {self.model}")
        logger.info(f"   Messages: {len(messages)}")
        logger.info(f"   Tools available: {len(tools)}")
        logger.info("=" * 60)

        formatted_tools = self._format_tools(tools)

        # Step 1: Initial request
        logger.info("📤 Step 1: Sending initial request to LLM")
        logger.debug(f"   User message: {messages[-1]['content'][:100]}")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=formatted_tools if formatted_tools else None,
        )

        message = response.choices[0].message

        # Step 2: Check for tool calls
        if message.tool_calls:
            logger.info("🔧 Step 2: LLM requested tool execution")
            logger.info(f"   Tool calls: {len(message.tool_calls)}")

            # Add assistant message with tool calls
            messages.append({
                "role": "assistant",
                "tool_calls": [
                    tc.model_dump() for tc in message.tool_calls
                ]
            })

            # Step 3: Execute each tool call
            logger.info("⚙️  Step 3: Executing tools...")
            for i, tool_call in enumerate(message.tool_calls, 1):
                function_name = tool_call.function.name
                function_args = tool_call.function.arguments

                logger.info(f"   [{i}/{len(message.tool_calls)}] Calling: {function_name}")
                logger.debug(f"      Arguments: {function_args[:200]}")

                # Execute the tool
                try:
                    import json
                    result = await tool_executor(function_name, json.loads(function_args))
                    tool_result = json.dumps({"result": result})
                    logger.info(f"      ✅ Tool succeeded")
                    logger.debug(f"      Result: {tool_result[:200]}")
                except Exception as e:
                    tool_result = json.dumps({"error": str(e)})
                    logger.error(f"      ❌ Tool failed: {str(e)}")

                # Add tool result message
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result
                })

            # Step 4: Get final streaming response
            logger.info("📤 Step 4: Sending tool results back to LLM")
            logger.info("📡 Step 5: Streaming final response...")

            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
            )

            chunk_count = 0
            total_chars = 0
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    chunk_count += 1
                    total_chars += len(content)
                    if chunk_count % 10 == 0:
                        logger.debug(f"   📦 Streamed {chunk_count} chunks ({total_chars} chars)")
                    yield content

            logger.info(f"✅ Step 6: Stream complete")
            logger.info(f"   Total chunks: {chunk_count}")
            logger.info(f"   Total characters: {total_chars}")

        else:
            # No tool calls, stream the response
            logger.info("ℹ️  Step 2: No tool calls requested")
            logger.info("📡 Step 3: Streaming direct response...")

            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
            )

            chunk_count = 0
            total_chars = 0
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    chunk_count += 1
                    total_chars += len(content)
                    if chunk_count % 10 == 0:
                        logger.debug(f"   📦 Streamed {chunk_count} chunks ({total_chars} chars)")
                    yield content

            logger.info(f"✅ Stream complete")
            logger.info(f"   Total chunks: {chunk_count}")
            logger.info(f"   Total characters: {total_chars}")

        logger.info("=" * 60)


# Singleton instance
llm_client = OpenRouterClient()
