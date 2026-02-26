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
