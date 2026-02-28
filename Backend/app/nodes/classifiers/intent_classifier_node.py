from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class IntentClassifierNode(BaseNode):
    node_type = "intent_classifier"
    category = "classifiers"
    display_name = "Intent Classifier"
    description = "Classify input intent and route to different branches"
    is_conditional = True
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "intents", "label": "Intent Labels", "type": "dynamic_list",
         "default": ["greeting", "question", "complaint"],
         "placeholder": "Enter intent label..."},
        {"key": "classificationPrompt", "label": "Classification Prompt", "type": "textarea",
         "default": "Classify the following user message into exactly one of these intents: {intents}.\n\nMessage: {message}\n\nRespond with ONLY the intent label, nothing else."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import HumanMessage
        provider = config.get("provider", "groq")
        intents = config.get("intents", ["greeting", "question", "complaint"])
        prompt_template = config.get("classificationPrompt",
            "Classify the following user message into exactly one of these intents: {intents}.\n\nMessage: {message}\n\nRespond with ONLY the intent label, nothing else.")

        message = ""
        msgs = state.get("messages", [])
        if msgs:
            message = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
        prompt_text = prompt_template.replace("{intents}", ", ".join(intents)).replace("{message}", message)

        llm = build_chat_model(provider, config)
        response = llm.invoke([HumanMessage(content=prompt_text)])
        classified = response.content.strip().lower()

        matched = intents[0] if intents else "unknown"
        for intent in intents:
            if intent.lower() == classified:
                matched = intent
                break
        return {"data": {"intent": matched}, "current_output": f"Intent: {matched}"}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        intents = config.get("intents", ["greeting", "question", "complaint"])
        cls_prompt = config.get("classificationPrompt", "Classify into: {intents}.\\nMessage: {message}\\nIntent:")
        imp, init = model_import_and_init(provider, config)
        return {
            "imports": {imp},
            "code": f"""
{safe_id}_llm = {init}

def {safe_id}(state):
    intents = {repr(intents)}
    template = {repr(cls_prompt)}
    message = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{intents}}", ", ".join(intents)).replace("{{message}}", message)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    classified = response.content.strip().lower()
    matched = intents[0]
    for intent in intents:
        if intent.lower() == classified:
            matched = intent
            break
    return {{"data": {{"intent": matched}}, "current_output": f"Intent: {{matched}}"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
