from app.nodes.base import BaseNode

# Restricted builtins for safe code execution
_SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool,
    "dict": dict, "enumerate": enumerate, "filter": filter,
    "float": float, "frozenset": frozenset, "int": int,
    "isinstance": isinstance, "issubclass": issubclass,
    "len": len, "list": list, "map": map, "max": max, "min": min,
    "print": print, "range": range, "repr": repr, "reversed": reversed,
    "round": round, "set": set, "slice": slice, "sorted": sorted,
    "str": str, "sum": sum, "tuple": tuple, "type": type, "zip": zip,
    "True": True, "False": False, "None": None,
}


class CustomToolNode(BaseNode):
    node_type = "tool_custom"
    category = "tools"
    display_name = "Custom Tool"
    description = "Write Python code that becomes a LangChain tool usable by agent nodes"
    fields = [
        {"key": "toolName", "label": "Tool Name", "type": "text",
         "default": "my_tool", "placeholder": "my_tool"},
        {"key": "toolDescription", "label": "Description", "type": "textarea",
         "default": "A custom tool", "placeholder": "Describe what this tool does..."},
        {"key": "code", "label": "Python Code", "type": "code",
         "default": "def run(input: str) -> str:\n    return input.upper()",
         "placeholder": "def run(input: str) -> str:\n    return input.upper()"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Tool"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.tools import StructuredTool

        code = config.get("code", "def run(input: str) -> str:\n    return input")
        tool_name = config.get("toolName", "my_tool")
        tool_desc = config.get("toolDescription", "A custom tool")

        # Execute user code in a restricted namespace
        namespace = {}
        exec(code, {"__builtins__": _SAFE_BUILTINS}, namespace)

        func = namespace.get("run")
        if not callable(func):
            return {
                "current_output": "Error: code must define a 'run' function",
                "data": {},
            }

        tool = StructuredTool.from_function(
            func=func,
            name=tool_name,
            description=tool_desc,
        )

        # Accumulate tools in state.data.tools
        existing_tools = state.get("data", {}).get("tools", [])
        return {
            "current_output": f"Tool '{tool_name}' created",
            "data": {"tools": [*existing_tools, tool]},
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        tool_name = config.get("toolName", "my_tool")
        tool_desc = config.get("toolDescription", "A custom tool")
        code = config.get("code", "def run(input: str) -> str:\n    return input")

        return {
            "imports": {"from langchain_core.tools import StructuredTool"},
            "code": f"""
# Custom tool: {tool_name}
{code}

{safe_id}_tool = StructuredTool.from_function(
    func=run,
    name={repr(tool_name)},
    description={repr(tool_desc)},
)

def {safe_id}(state):
    tools = state.get("data", {{}}).get("tools", [])
    return {{"current_output": "Tool '{tool_name}' created", "data": {{"tools": [*tools, {safe_id}_tool]}}}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
