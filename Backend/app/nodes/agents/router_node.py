import json
from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class RouterNode(BaseNode):
    node_type = "agent_router"
    category = "agents"
    display_name = "Multi-Agent Router"
    description = "LLM-powered router that directs input to different sub-workflows based on intent"
    is_conditional = True
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "routes", "label": "Routes", "type": "dynamic_list",
         "default": ["general", "technical", "creative"],
         "placeholder": "route_name"},
        {"key": "routingPrompt", "label": "Routing Prompt", "type": "textarea",
         "default": "You are a routing agent. Based on the user's message, determine which specialist should handle the request.\n\nAvailable routes: {routes}\n\nRoute descriptions:\n- general: General-purpose questions and conversation\n- technical: Technical/coding questions\n- creative: Creative writing and brainstorming\n\nUser message: {message}\n\nRespond with ONLY the route name, nothing else."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import HumanMessage

        provider = config.get("provider", "groq")
        routes = config.get("routes", ["general", "technical", "creative"])
        prompt_template = config.get("routingPrompt",
            "Route the message to one of: {routes}\n\nMessage: {message}\n\nRoute:")

        # Get the message to route
        message = ""
        msgs = state.get("messages", [])
        if msgs:
            message = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])

        # Build routing prompt
        prompt_text = prompt_template.replace("{routes}", ", ".join(routes)).replace("{message}", message)

        llm = build_chat_model(provider, config)
        response = llm.invoke([HumanMessage(content=prompt_text)])
        routed = response.content.strip().lower()

        # Match to a known route
        matched = routes[0] if routes else "default"
        for route in routes:
            if route.lower() == routed:
                matched = route
                break

        return {
            "current_output": f"Routed to: {matched}",
            "data": {"intent": matched, "router_decision": matched},
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        routes = config.get("routes", ["general", "technical", "creative"])
        routing_prompt = config.get("routingPrompt",
            "Route to one of: {routes}\\nMessage: {message}\\nRoute:")
        imp, init = model_import_and_init(provider, config)

        return {
            "imports": {imp},
            "code": f"""
{safe_id}_llm = {init}

def {safe_id}(state):
    routes = {repr(routes)}
    template = {repr(routing_prompt)}
    message = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{routes}}", ", ".join(routes)).replace("{{message}}", message)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    routed = response.content.strip().lower()
    matched = routes[0]
    for route in routes:
        if route.lower() == routed:
            matched = route
            break
    return {{"current_output": f"Routed to: {{matched}}", "data": {{"intent": matched, "router_decision": matched}}}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
