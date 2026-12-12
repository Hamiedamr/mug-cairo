"""Agent turn streaming with stream_mode=["messages", "updates"] and thread history."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from typing import Any

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.store.base import BaseStore

from mug_cairo_agent.models import (
    AgentContext,
    ChatMessageRecord,
    ChatResponse,
    ThreadHistoryResponse,
    ToolCallTrace,
)
from mug_cairo_agent.repositories.memory import list_user_preferences


def _tool_status(message: ToolMessage) -> str:
    return "error" if message.status == "error" else "success"


def extract_tool_traces(messages: Sequence[BaseMessage]) -> list[ToolCallTrace]:
    """Pair AIMessage.tool_calls with their ToolMessage outputs."""
    traces: dict[str, ToolCallTrace] = {}
    for msg in messages:
        if isinstance(msg, AIMessage):
            for call in msg.tool_calls:
                call_id = str(call.get("id") or f"call-{len(traces) + 1}")
                traces[call_id] = ToolCallTrace(
                    tool_call_id=call_id, name=call["name"], args=dict(call["args"])
                )
        elif isinstance(msg, ToolMessage):
            trace = traces.setdefault(
                msg.tool_call_id,
                ToolCallTrace(tool_call_id=msg.tool_call_id, name=msg.name or "tool"),
            )
            trace.output = msg.text
            trace.status = _tool_status(msg)  # type: ignore[assignment]
    return list(traces.values())


async def stream_agent_turn(
    agent: Any,
    store: BaseStore,
    *,
    user_id: str,
    thread_id: str,
    message: str,
) -> AsyncIterator[dict[str, Any]]:
    """Run one turn and yield thinking, token, tool_call, tool_result, and done events."""
    thinking: list[str] = []
    tokens: list[str] = []
    final_reply = ""
    traces: dict[str, ToolCallTrace] = {}

    async for mode, chunk in agent.astream(
        {"messages": [{"role": "user", "content": message}]},
        config={"configurable": {"thread_id": thread_id, "user_id": user_id}},
        context=AgentContext(user_id=user_id, thread_id=thread_id),
        stream_mode=["messages", "updates"],
    ):
        if mode == "messages":
            msg, metadata = chunk
            if metadata.get("langgraph_node") != "model" or not isinstance(
                msg, (AIMessage, AIMessageChunk)
            ):
                continue
            for block in msg.content_blocks:
                if block["type"] == "reasoning":
                    text = str(block.get("reasoning") or "")
                    if text:
                        thinking.append(text)
                        yield {"type": "thinking", "content": text}
                elif block["type"] == "text":
                    text = str(block.get("text") or "")
                    if text:
                        tokens.append(text)
                        yield {"type": "token", "content": text}
        elif mode == "updates":
            for update in chunk.values():
                if not isinstance(update, dict):
                    continue
                for msg in update.get("messages") or []:
                    if isinstance(msg, AIMessage):
                        for call in msg.tool_calls:
                            call_id = str(call.get("id") or f"call-{len(traces) + 1}")
                            trace = ToolCallTrace(
                                tool_call_id=call_id, name=call["name"], args=dict(call["args"])
                            )
                            traces[call_id] = trace
                            yield {"type": "tool_call", "tool_call": trace.model_dump(mode="json")}
                        if msg.text.strip():
                            final_reply = msg.text
                    elif isinstance(msg, ToolMessage):
                        trace = traces.setdefault(
                            msg.tool_call_id,
                            ToolCallTrace(tool_call_id=msg.tool_call_id, name=msg.name or "tool"),
                        )
                        trace.output = msg.text
                        trace.status = _tool_status(msg)  # type: ignore[assignment]
                        yield {"type": "tool_result", "tool_call": trace.model_dump(mode="json")}

    preferences = await list_user_preferences(store, user_id)
    yield {
        "type": "done",
        "user_id": user_id,
        "thread_id": thread_id,
        "reply": final_reply or "".join(tokens),
        "thinking": "".join(thinking),
        "tool_calls": [t.model_dump(mode="json") for t in traces.values()],
        "preferences": [p.model_dump(mode="json") for p in preferences],
    }


async def run_agent_turn(
    agent: Any,
    store: BaseStore,
    *,
    user_id: str,
    thread_id: str,
    message: str,
) -> ChatResponse:
    """Run one turn to completion and return the final ChatResponse."""
    done: dict[str, Any] = {}
    async for event in stream_agent_turn(
        agent, store, user_id=user_id, thread_id=thread_id, message=message
    ):
        if event["type"] == "done":
            done = event
    return ChatResponse.model_validate({k: v for k, v in done.items() if k != "type"})


async def read_thread_history(agent: Any, thread_id: str) -> ThreadHistoryResponse:
    """Read short-term checkpointed messages and tool traces for a thread."""
    snapshot = await agent.aget_state({"configurable": {"thread_id": thread_id}})
    messages: list[BaseMessage] = list((snapshot.values or {}).get("messages", []))
    records: list[ChatMessageRecord] = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            records.append(ChatMessageRecord(role="user", content=msg.text))
        elif isinstance(msg, AIMessage):
            if msg.text or msg.tool_calls:
                records.append(
                    ChatMessageRecord(
                        role="assistant",
                        content=msg.text,
                        tool_calls=[dict(tc) for tc in msg.tool_calls],
                    )
                )
        elif isinstance(msg, ToolMessage):
            records.append(ChatMessageRecord(role="tool", name=msg.name, content=msg.text))
        elif isinstance(msg, SystemMessage):
            records.append(ChatMessageRecord(role="system", content=msg.text))
    return ThreadHistoryResponse(
        thread_id=thread_id, messages=records, tool_calls=extract_tool_traces(messages)
    )
