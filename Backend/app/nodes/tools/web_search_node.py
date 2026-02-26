from app.nodes.base import BaseNode


class WebSearchNode(BaseNode):
    node_type = "tool_web_search"
    category = "tools"
    display_name = "Web Search"
    description = "Search the web using DuckDuckGo (free) or Tavily (API key required)"
    fields = [
        {"key": "provider", "label": "Search Provider", "type": "select",
         "options": ["duckduckgo", "tavily"], "default": "duckduckgo"},
        {"key": "maxResults", "label": "Max Results", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5},
    ]
    input_ports = [{"id": "in", "label": "Query"}]
    output_ports = [{"id": "out", "label": "Tool"}]
