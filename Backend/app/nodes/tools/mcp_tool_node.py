from app.nodes.base import BaseNode


class MCPToolNode(BaseNode):
    node_type = "tool_mcp"
    category = "tools"
    display_name = "MCP Tools"
    description = "Connect to MCP (Model Context Protocol) servers to use their tools in workflows"
    fields = [
        {"key": "serverUrl", "label": "MCP Server URL", "type": "text",
         "placeholder": "http://localhost:3001/sse"},
        {"key": "serverType", "label": "Server Type", "type": "select",
         "options": ["sse", "stdio"], "default": "sse"},
        {"key": "command", "label": "Command (stdio only)", "type": "text",
         "placeholder": "npx", "default": ""},
        {"key": "args", "label": "Arguments (stdio only)", "type": "dynamic_list",
         "default": [], "placeholder": "argument"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Tools"}]

    def execute(self, state: dict, config: dict) -> dict:
        import asyncio

        server_type = config.get("serverType", "sse")
        server_url = config.get("serverUrl", "")
        command = config.get("command", "")
        args = config.get("args", [])

        if not server_url and server_type == "sse":
            return {
                "current_output": "Error: MCP Server URL is required for SSE transport",
                "data": {},
            }

        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient

            # Build server config
            if server_type == "sse":
                servers = {
                    "mcp_server": {
                        "url": server_url,
                        "transport": "sse",
                    }
                }
            else:
                servers = {
                    "mcp_server": {
                        "command": command,
                        "args": [a for a in args if a],
                        "transport": "stdio",
                    }
                }

            # Connect and get tools synchronously
            async def _get_tools():
                async with MultiServerMCPClient(servers) as client:
                    return client.get_tools()

            try:
                loop = asyncio.get_running_loop()
                # We're in an async context already (LangGraph node execution)
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    tools = loop.run_in_executor(pool, lambda: asyncio.run(_get_tools()))
                    tools = asyncio.get_event_loop().run_until_complete(tools)
            except RuntimeError:
                tools = asyncio.run(_get_tools())

            existing_tools = state.get("data", {}).get("tools", [])
            tool_names = [t.name for t in tools]

            return {
                "current_output": f"MCP tools loaded: {', '.join(tool_names)}",
                "data": {"tools": [*existing_tools, *tools]},
            }

        except ImportError:
            return {
                "current_output": "Error: langchain-mcp-adapters not installed. Run: pip install langchain-mcp-adapters",
                "data": {},
            }
        except Exception as e:
            return {
                "current_output": f"MCP connection error: {str(e)}",
                "data": {},
            }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        server_type = config.get("serverType", "sse")
        server_url = config.get("serverUrl", "")
        command = config.get("command", "")
        args = config.get("args", [])

        if server_type == "sse":
            server_config = f'{{"url": {repr(server_url)}, "transport": "sse"}}'
        else:
            server_config = f'{{"command": {repr(command)}, "args": {repr(args)}, "transport": "stdio"}}'

        return {
            "imports": {"from langchain_mcp_adapters.client import MultiServerMCPClient"},
            "code": f"""
{safe_id}_servers = {{"mcp_server": {server_config}}}

async def {safe_id}(state):
    async with MultiServerMCPClient({safe_id}_servers) as client:
        tools = client.get_tools()
    existing = state.get("data", {{}}).get("tools", [])
    return {{"data": {{"tools": [*existing, *tools]}}}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
