from app.nodes.base import BaseNode


class PostgresQueryNode(BaseNode):
    node_type = "postgres_query"
    category = "custom"
    display_name = "PostgreSQL Query"
    description = "Execute a SQL query against a PostgreSQL database"
    fields = [
        {"key": "connectionString", "label": "Connection String", "type": "text", "default": "postgresql://user:pass@localhost:5432/mydb"},
        {"key": "query", "label": "SQL Query", "type": "textarea", "default": "SELECT 1;"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import AIMessage
        import psycopg2
        conn = psycopg2.connect(config.get("connectionString", ""))
        try:
            cur = conn.cursor()
            cur.execute(config.get("query", "SELECT 1"))
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
                result = str([dict(zip(cols, r)) for r in rows])
            else:
                conn.commit()
                result = f"Rows affected: {cur.rowcount}"
        finally:
            conn.close()
        return {"messages": [AIMessage(content=result)], "current_output": result}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        conn_str = config.get("connectionString", "")
        query = config.get("query", "SELECT 1")
        return {
            "imports": {"import psycopg2"},
            "code": f"""
def {safe_id}(state):
    conn = psycopg2.connect({repr(conn_str)})
    try:
        cur = conn.cursor()
        cur.execute({repr(query)})
        if cur.description:
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            result = str([dict(zip(cols, r)) for r in rows])
        else:
            conn.commit()
            result = f"Rows affected: {{cur.rowcount}}"
    finally:
        conn.close()
    return {{"messages": [AIMessage(content=result)], "current_output": result}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
