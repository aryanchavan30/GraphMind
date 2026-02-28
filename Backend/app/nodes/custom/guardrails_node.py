from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class GuardrailsNode(BaseNode):
    node_type = "guardrails"
    category = "custom"
    display_name = "Guardrails"
    description = "Input/output validation guardrails that check content against rules"
    is_conditional = True
    fields = [
        {"key": "mode", "label": "Mode", "type": "select",
         "options": ["input", "output", "both"], "default": "input"},
        {"key": "blockedTopics", "label": "Blocked Topics", "type": "dynamic_list",
         "default": [], "placeholder": "Enter a blocked topic..."},
        {"key": "maxLength", "label": "Max Output Length", "type": "number",
         "default": 0, "min": 0, "max": 100000, "step": 100},
        {"key": "customRules", "label": "Custom Rules (prompt)", "type": "textarea",
         "default": "", "placeholder": "Additional rules to check against..."},
        {"key": "action", "label": "On Violation", "type": "select",
         "options": ["block", "warn", "rephrase"], "default": "block"},
        {"key": "provider", "label": "LLM Provider (for rule checking)", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import HumanMessage

        blocked_topics = config.get("blockedTopics", [])
        max_length = int(config.get("maxLength", 0))
        custom_rules = config.get("customRules", "")
        action = config.get("action", "block")
        provider = config.get("provider", "groq")

        # Get the text to check
        messages = state.get("messages", [])
        text_to_check = ""
        if messages:
            last = messages[-1]
            text_to_check = last.content if hasattr(last, "content") else str(last)

        violations = []

        # Check max length
        if max_length > 0 and len(text_to_check) > max_length:
            violations.append(f"Content exceeds max length ({len(text_to_check)}/{max_length})")

        # Check blocked topics using LLM
        if blocked_topics or custom_rules:
            llm = build_chat_model(provider, config)

            check_prompt = "Analyze the following text and determine if it violates any rules.\n\n"
            if blocked_topics:
                check_prompt += f"Blocked topics: {', '.join(blocked_topics)}\n"
            if custom_rules:
                check_prompt += f"Additional rules: {custom_rules}\n"
            check_prompt += f"\nText to check:\n{text_to_check}\n\n"
            check_prompt += "Respond with ONLY 'pass' if the text is acceptable, or 'blocked: <reason>' if it violates a rule."

            response = llm.invoke([HumanMessage(content=check_prompt)])
            result = response.content.strip().lower()

            if result.startswith("blocked"):
                reason = result.replace("blocked:", "").replace("blocked", "").strip()
                violations.append(reason or "Content violates guardrail rules")

        if violations:
            violation_text = "; ".join(violations)
            if action == "block":
                return {
                    "current_output": f"Blocked: {violation_text}",
                    "data": {"intent": "blocked", "guardrail_violations": violations},
                }
            elif action == "warn":
                return {
                    "current_output": f"Warning: {violation_text}. Content passed through.",
                    "data": {"intent": "pass", "guardrail_warnings": violations},
                }
            else:  # rephrase
                llm = build_chat_model(provider, config)
                rephrase_prompt = (
                    f"Rephrase the following text to avoid these issues: {violation_text}\n\n"
                    f"Original: {text_to_check}\n\nRephrased:"
                )
                rephrased = llm.invoke([HumanMessage(content=rephrase_prompt)])
                return {
                    "current_output": rephrased.content.strip(),
                    "data": {"intent": "pass", "guardrail_rephrased": True},
                    "messages": [HumanMessage(content=rephrased.content.strip())],
                }

        return {
            "current_output": text_to_check,
            "data": {"intent": "pass"},
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        blocked_topics = config.get("blockedTopics", [])
        custom_rules = config.get("customRules", "")
        action = config.get("action", "block")
        max_length = int(config.get("maxLength", 0))
        imp, init = model_import_and_init(provider, config)

        return {
            "imports": {imp},
            "code": f"""
{safe_id}_llm = {init}

def {safe_id}(state):
    messages = state.get("messages", [])
    text = messages[-1].content if messages else ""
    blocked_topics = {repr(blocked_topics)}
    max_length = {max_length}
    violations = []

    if max_length > 0 and len(text) > max_length:
        violations.append(f"Content exceeds max length ({{len(text)}}/{{max_length}})")

    if blocked_topics or {repr(bool(custom_rules))}:
        prompt = "Analyze this text for rule violations.\\n"
        if blocked_topics:
            prompt += f"Blocked topics: {{', '.join(blocked_topics)}}\\n"
        prompt += {repr('Additional rules: ' + custom_rules + chr(10) if custom_rules else '')}
        prompt += f"Text: {{text}}\\nRespond 'pass' or 'blocked: reason'."
        result = {safe_id}_llm.invoke([HumanMessage(content=prompt)]).content.strip().lower()
        if result.startswith("blocked"):
            violations.append(result.replace("blocked:", "").strip())

    if violations:
        return {{"current_output": f"Blocked: {{'; '.join(violations)}}", "data": {{"intent": "blocked"}}}}
    return {{"current_output": text, "data": {{"intent": "pass"}}}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
