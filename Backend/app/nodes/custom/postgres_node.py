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
