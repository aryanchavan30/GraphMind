import json
from datetime import datetime, timezone
from app.nodes.base import BaseNode


class LongTermMemoryNode(BaseNode):
    node_type = "memory_long_term"
    category = "memory"
    display_name = "Long-Term Memory"
    description = "Persist conversation context across workflow executions using database-backed memory"
    fields = [
        {"key": "memoryKey", "label": "Memory Key", "type": "text",
         "default": "conversation", "placeholder": "conversation"},
        {"key": "maxMessages", "label": "Max Messages", "type": "number",
         "default": 50, "min": 1, "max": 500, "step": 1},
        {"key": "mode", "label": "Mode", "type": "select",
         "options": ["load_and_save", "load_only", "save_only"],
         "default": "load_and_save"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        """Load previous messages from DB, merge with current, and save after."""
        import asyncio

        memory_key = config.get("memoryKey", "conversation")
        max_messages = int(config.get("maxMessages", 50))
        mode = config.get("mode", "load_and_save")
        user_id = config.get("_user_id")  # injected by executor if available

        messages = list(state.get("messages", []))
        loaded_count = 0

        if mode in ("load_and_save", "load_only") and user_id:
            # Load previous messages from DB
            try:
                prev_messages = asyncio.get_event_loop().run_until_complete(
                    self._load_memory(user_id, memory_key)
                )
            except RuntimeError:
                # Already in an async context — use a helper
                prev_messages = _sync_load_memory(user_id, memory_key)

            if prev_messages:
                loaded_count = len(prev_messages)
                # Prepend loaded messages before current messages
                from langchain_core.messages import HumanMessage, AIMessage
                restored = []
                for m in prev_messages[-max_messages:]:
                    role = m.get("role", "human")
                    content = m.get("content", "")
                    if role == "ai":
                        restored.append(AIMessage(content=content))
                    else:
                        restored.append(HumanMessage(content=content))
                messages = restored + messages

        if mode in ("load_and_save", "save_only") and user_id:
            # Save current messages to DB
            to_save = []
            for m in messages[-max_messages:]:
                role = "ai" if getattr(m, "type", "") == "ai" else "human"
                content = m.content if hasattr(m, "content") else str(m)
                to_save.append({"role": role, "content": content})
            try:
                asyncio.get_event_loop().run_until_complete(
                    self._save_memory(user_id, memory_key, to_save)
                )
            except RuntimeError:
                _sync_save_memory(user_id, memory_key, to_save)

        return {
            "messages": messages[len(state.get("messages", [])):] if loaded_count > 0 else [],
            "current_output": f"Memory '{memory_key}': loaded {loaded_count} messages",
            "data": {"memory_loaded": loaded_count},
        }

    @staticmethod
    async def _load_memory(user_id: str, memory_key: str) -> list[dict]:
        from app.db.database import async_session
        from app.db.models import ConversationMemory
        from sqlalchemy import select

        async with async_session() as session:
            result = await session.execute(
                select(ConversationMemory).where(
                    ConversationMemory.user_id == user_id,
                    ConversationMemory.memory_key == memory_key,
                )
            )
            row = result.scalar_one_or_none()
            return row.messages if row else []

    @staticmethod
    async def _save_memory(user_id: str, memory_key: str, messages: list[dict]):
        from app.db.database import async_session
        from app.db.models import ConversationMemory
        from sqlalchemy import select

        async with async_session() as session:
            result = await session.execute(
                select(ConversationMemory).where(
                    ConversationMemory.user_id == user_id,
                    ConversationMemory.memory_key == memory_key,
                )
            )
            row = result.scalar_one_or_none()
            if row:
                row.messages = messages
                row.updated_at = datetime.now(timezone.utc)
            else:
                row = ConversationMemory(
                    user_id=user_id,
                    memory_key=memory_key,
                    messages=messages,
                )
                session.add(row)
            await session.commit()

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        return {
            "imports": set(),
            "code": f"""
def {safe_id}(state):
    # Long-term memory: in exported code, implement your own persistence
    return state
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }


def _sync_load_memory(user_id, memory_key):
    """Helper for loading memory when we're already in an async context."""
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(LongTermMemoryNode._load_memory(user_id, memory_key))
    finally:
        loop.close()


def _sync_save_memory(user_id, memory_key, messages):
    """Helper for saving memory when we're already in an async context."""
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(LongTermMemoryNode._save_memory(user_id, memory_key, messages))
    finally:
        loop.close()
