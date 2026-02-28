from app.nodes.base import BaseNode


class MySQLQueryNode(BaseNode):
    node_type = "mysql_query"
    category = "custom"
    display_name = "MySQL Query"
    description = "Execute a SQL query against a MySQL database"
    fields = [
        {"key": "host", "label": "Host", "type": "text", "default": "localhost"},
        {"key": "port", "label": "Port", "type": "text", "default": "3306"},
        {"key": "user", "label": "User", "type": "text", "default": "root"},
        {"key": "password", "label": "Password", "type": "text", "default": ""},
        {"key": "database", "label": "Database", "type": "text", "default": ""},
        {"key": "query", "label": "SQL Query", "type": "textarea", "default": "SELECT 1;"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import AIMessage
        import mysql.connector
        conn = mysql.connector.connect(
            host=config.get("host", "localhost"),
            port=int(config.get("port", 3306)),
            user=config.get("user", "root"),
            password=config.get("password", ""),
            database=config.get("database", ""),
        )
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(config.get("query", "SELECT 1"))
            if cur.description:
                result = str(cur.fetchall())
            else:
                conn.commit()
                result = f"Rows affected: {cur.rowcount}"
        finally:
            conn.close()
        return {"messages": [AIMessage(content=result)], "current_output": result}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        host = config.get("host", "localhost")
        port = config.get("port", 3306)
        user = config.get("user", "root")
        password = config.get("password", "")
        database = config.get("database", "")
        query = config.get("query", "SELECT 1")
        return {
            "imports": {"import mysql.connector"},
            "code": f"""
def {safe_id}(state):
    conn = mysql.connector.connect(host={repr(host)}, port={port}, user={repr(user)}, password={repr(password)}, database={repr(database)})
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute({repr(query)})
        if cur.description:
            result = str(cur.fetchall())
        else:
            conn.commit()
            result = f"Rows affected: {{cur.rowcount}}"
    finally:
        conn.close()
    return {{"messages": [AIMessage(content=result)], "current_output": result}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
