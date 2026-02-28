import json
from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class StructuredOutputNode(BaseNode):
    node_type = "structured_output"
    category = "models"
    display_name = "Structured Output"
    description = "Force LLM output to conform to a user-defined JSON schema"
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "openai"},
        {"key": "model", "label": "Model", "type": "select",
         "options": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1-nano"],
         "default": "gpt-4o-mini"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "schema", "label": "JSON Schema", "type": "json",
         "placeholder": '{"name": "string", "age": "integer", "summary": "string"}'},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "Extract the requested information from the user message."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def _parse_schema(self, schema_str: str) -> dict:
        """Parse user-provided simple schema into a JSON Schema dict."""
        try:
            raw = json.loads(schema_str) if isinstance(schema_str, str) else schema_str
        except (json.JSONDecodeError, TypeError):
            return {"type": "object", "properties": {}, "required": []}

        # If it's already a proper JSON Schema, use as-is
        if "type" in raw and "properties" in raw:
            return raw

        # Simple format: {"name": "string", "age": "integer"}
        type_map = {
            "string": "string", "str": "string",
            "integer": "integer", "int": "integer",
            "number": "number", "float": "number",
            "boolean": "boolean", "bool": "boolean",
            "array": "array", "list": "array",
            "object": "object", "dict": "object",
        }
        properties = {}
        required = []
        for key, val in raw.items():
            json_type = type_map.get(str(val).lower(), "string")
            properties[key] = {"type": json_type}
            required.append(key)

        return {
            "type": "object",
            "properties": properties,
            "required": required,
        }

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import SystemMessage, HumanMessage

        provider = config.get("provider", "openai")
        model = build_chat_model(provider, config)
        schema = self._parse_schema(config.get("schema", "{}"))
        system_prompt = config.get("systemPrompt", "Extract the requested information.")

        # Use with_structured_output for providers that support it
        structured_model = model.with_structured_output(schema)

        messages = state.get("messages", [])
        msgs = [SystemMessage(content=system_prompt)] + messages
        result = structured_model.invoke(msgs)

        # result is a dict matching the schema
        result_str = json.dumps(result, indent=2, default=str)
        return {
            "current_output": result_str,
            "data": {"structured_output": result},
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "openai")
        schema_str = config.get("schema", "{}")
        system_prompt = config.get("systemPrompt", "Extract the requested information.")
        imp, init = model_import_and_init(provider, config)

        return {
            "imports": {imp, "import json"},
            "code": f"""
{safe_id}_model = {init}
{safe_id}_schema = json.loads({repr(schema_str)}) if isinstance({repr(schema_str)}, str) else {repr(schema_str)}

def {safe_id}(state):
    structured = {safe_id}_model.with_structured_output({safe_id}_schema)
    msgs = [SystemMessage(content={repr(system_prompt)})] + state["messages"]
    result = structured.invoke(msgs)
    return {{"current_output": json.dumps(result, indent=2, default=str), "data": {{"structured_output": result}}}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
