import json
from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class CustomRecipeNode(BaseNode):
    node_type = "custom_recipe"
    category = "custom"
    display_name = "Custom Recipe"
    description = "Custom LLM recipe with prompt template and variables"
    fields = [
        {"key": "recipeName", "label": "Recipe Name", "type": "text", "default": "My Recipe"},
        {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
         "default": "Process the following input:\n\n{input}",
         "placeholder": "Use {input} for user input, and custom {variable} names..."},
        {"key": "variables", "label": "Variables (JSON)", "type": "textarea",
         "default": "{}", "placeholder": '{"key": "value"}'},
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import HumanMessage
        provider = config.get("provider", "groq")
        template = config.get("promptTemplate", "{input}")
        variables_raw = config.get("variables", "{}")
        try:
            variables = json.loads(variables_raw) if isinstance(variables_raw, str) else variables_raw
        except json.JSONDecodeError:
            variables = {}
        input_text = ""
        msgs = state.get("messages", [])
        if msgs:
            input_text = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
        prompt_text = template.replace("{input}", input_text)
        for k, v in variables.items():
            prompt_text = prompt_text.replace(f"{{{k}}}", str(v))

        llm = build_chat_model(provider, config)
        response = llm.invoke([HumanMessage(content=prompt_text)])
        return {"messages": [response], "current_output": response.content}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        template = config.get("promptTemplate", "{input}")
        imp, init = model_import_and_init(provider, config)
        return {
            "imports": {imp},
            "code": f"""
{safe_id}_llm = {init}

def {safe_id}(state):
    template = {repr(template)}
    input_text = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{input}}", input_text)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    return {{"messages": [response], "current_output": response.content}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
