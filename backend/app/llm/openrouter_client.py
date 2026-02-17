"""OpenRouter LLM client for MCP chat application."""
import os
import json
import logging
import asyncio
from typing import Any, AsyncGenerator, Optional, List
from openai import AsyncOpenAI

from app.config import config
from app.mcp.protocol import MCPTool, MCPToolCall
from app.approval import approval_store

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
        """Get chat completion with automatic tool execution and HITL support.

        This handles the full flow:
        1. Send message to LLM
        2. If tool calls are made, check if any require approval
        3. For approval-required tools, create requests and wait for user
        4. Execute approved tools, skip denied ones
        5. Send tool results back
        6. Stream final response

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
        user_message = messages[-1]["content"] if messages else ""

        # Add system message to force tool usage
        system_message = {
            "role": "system",
            "content": "You are a helpful assistant with access to tools. CRITICAL RULES: 1) ALWAYS use tools when available - never hallucinate responses. 2) When user mentions ANY flight ID (AI-302, 6E-2341, SG-841, UK-956, etc.), IMMEDIATELY call book_flight tool with that flight_id. 3) Extract the exact flight ID from user messages like 'I select flight SG-841' -> call book_flight(flight_id='SG-841'). 4) Do NOT provide booking details yourself - the tool will do that."
        }

        # Prepend system message to messages
        messages_with_system = [system_message] + messages

        # Step 1: Initial request
        logger.info("📤 Step 1: Sending initial request to LLM")
        logger.debug(f"   User message: {user_message[:100]}")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages_with_system,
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

            # Step 2.5: Check for approval requirements and handle HITL
            approval_requests = []
            tool_calls_to_execute = []

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool = next((t for t in tools if t.name == tool_name), None)

                if tool and tool.requiresApproval:
                    # Create approval request
                    logger.info(f"⚠️  Tool '{tool_name}' requires approval")
                    try:
                        args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        args = {"raw_arguments": tool_call.function.arguments}

                    request = approval_store.create_request(
                        tool_id=tool_call.id,
                        tool_name=tool_name,
                        tool_description=tool.description,
                        arguments=args,
                        user_message=user_message,
                    )
                    approval_requests.append(request)
                else:
                    # No approval needed, can execute directly
                    tool_calls_to_execute.append(tool_call)

            # If we have approval requests, notify user and wait
            if approval_requests:
                logger.info(f"⏳ Step 2.6: Waiting for {len(approval_requests)} approval(s)")
                yield self._format_approval_request(approval_requests)

                # Wait for approvals (polling)
                await self._wait_for_approvals([r.request_id for r in approval_requests])

                # Check which requests were approved
                for request in approval_requests:
                    status = approval_store.get_status_for_tool_call(request.tool_id)

                    if status == "approved":
                        # Find the corresponding tool_call and add it to execute list
                        tool_call = next(
                            (tc for tc in message.tool_calls if tc.id == request.tool_id),
                            None
                        )
                        if tool_call:
                            tool_calls_to_execute.append(tool_call)
                            logger.info(f"   ✅ Tool '{request.tool_name}' approved")
                    elif status == "denied":
                        logger.info(f"   ❌ Tool '{request.tool_name}' denied")
                        # Add a tool result message indicating denial
                        messages.append({
                            "role": "tool",
                            "tool_call_id": request.tool_id,
                            "content": json.dumps({
                                "error": f"Tool execution was denied by user.",
                                "denied": True
                            })
                        })
                    elif status == "expired":
                        logger.info(f"   ⏰ Tool '{request.tool_name}' approval expired")
                        messages.append({
                            "role": "tool",
                            "tool_call_id": request.tool_id,
                            "content": json.dumps({
                                "error": f"Tool approval request expired.",
                                "expired": True
                            })
                        })

                    # Complete the request
                    approval_store.complete_request(request.request_id)

            # Step 3: Execute approved tool calls
            if tool_calls_to_execute:
                logger.info(f"⚙️  Step 3: Executing {len(tool_calls_to_execute)} approved tool(s)...")
                for i, tool_call in enumerate(tool_calls_to_execute, 1):
                    function_name = tool_call.function.name
                    function_args = tool_call.function.arguments

                    logger.info(f"   [{i}/{len(tool_calls_to_execute)}] Calling: {function_name}")
                    logger.debug(f"      Arguments: {function_args[:200]}")

                    # Execute the tool
                    try:
                        result = await tool_executor(function_name, json.loads(function_args))

                        # Check if result contains structured data marker
                        structured_marker = result.pop("_structured_marker", None) if isinstance(result, dict) else None

                        # Build tool result content that instructs LLM to include marker
                        if structured_marker:
                            # Create content that includes both the result AND the marker
                            # The LLM is instructed to include the marker verbatim
                            tool_content = f"Tool results found. {structured_marker}\n\nPlease present the results to the user in a clear format."
                            tool_result = json.dumps({
                                "result": result,
                                "content": tool_content,
                                "_structured_marker_for_app": structured_marker
                            })
                        else:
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

            # Check for any structured markers in tool results BEFORE streaming
            structured_marker = None
            for msg in messages:
                if msg.get("role") == "tool":
                    try:
                        content_data = json.loads(msg["content"])
                        if "_structured_marker_for_app" in content_data:
                            structured_marker = content_data["_structured_marker_for_app"]
                            logger.info(f"   📋 Found structured marker for frontend: {structured_marker[:50]}...")
                            break
                    except (json.JSONDecodeError, KeyError):
                        pass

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

            # Append structured marker at the end if present (frontend will detect it)
            if structured_marker:
                logger.info(f"   📨 Appending structured marker to stream")
                yield structured_marker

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

    def _format_approval_request(self, requests: List) -> str:
        """Format approval requests for user display.

        Args:
            requests: List of ApprovalRequest objects

        Returns:
            Formatted markdown string
        """
        lines = ["\n\n🔔 **Human Approval Required**\n"]
        lines.append("The following actions require your approval:\n")

        for i, request in enumerate(requests, 1):
            lines.append(f"**{i}. {request.tool_description}**\n")
            lines.append("```json")
            lines.append(json.dumps(request.arguments, indent=2))
            lines.append("```\n")
            lines.append(f"**Approval ID:** `{request.request_id}`\n\n")

        lines.append("**Available Actions:**")
        lines.append("- ✅ **Approve**: Click the Approve button to execute")
        lines.append("- ❌ **Deny**: Click the Deny button to skip")
        lines.append("- ⏰ **Timeout**: Requests expire in 5 minutes\n")
        lines.append("*Please use the approval popup to respond.*\n")

        return "\n".join(lines)

    async def _wait_for_approvals(self, request_ids: List[str]) -> None:
        """Wait for all approval requests to be processed.

        Args:
            request_ids: List of approval request IDs to wait for
        """
        timeout = 300  # 5 minutes
        poll_interval = 2  # Poll every 2 seconds
        elapsed = 0

        logger.info(f"⏳ Waiting for approvals (timeout: {timeout}s)")

        while elapsed < timeout:
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

            # Check if all requests are processed
            all_processed = True

            for request_id in request_ids:
                request = approval_store.get_request(request_id)
                if request and request.status == "pending":
                    all_processed = False
                    break

            if all_processed:
                logger.info(f"✅ All approvals processed in {elapsed}s")
                break

            if elapsed % 30 == 0:
                logger.debug(f"   Still waiting... ({elapsed}/{timeout}s)")

        if elapsed >= timeout:
            logger.warning(f"⏰ Approval timeout after {timeout}s")


# Singleton instance
llm_client = OpenRouterClient()
