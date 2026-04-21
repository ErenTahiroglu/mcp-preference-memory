import sys
import json
import logging
from storage import PreferenceStorage

# Configure logging to stderr since stdout is used for MCP communication
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("preference-server")

# Initialize SQLite-backed storage
storage = PreferenceStorage()

def send_response(response_id, result=None, error=None):
    response = {
        "jsonrpc": "2.0",
        "id": response_id
    }
    if error:
        response["error"] = error
    else:
        response["result"] = result
    
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()

def handle_list_tools(request_id):
    """Returns the complete list of tools with their JSON Schema definitions."""
    tools = [
        {
            "name": "store_preference",
            "description": "Store or update a coding preference with rich metadata (SQLite V2).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Category like 'tech-stack', 'style', 'rules'"},
                    "key": {"type": "string", "description": "Key name for the preference"},
                    "value": {"type": "string", "description": "The preference content/value (Max 5000 chars)"},
                    "project_id": {"type": "string", "description": "Project ID for scoping (default: 'global')"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "List of tags for filtering"},
                    "priority": {"type": "integer", "description": "Priority level (default: 0)"}
                },
                "required": ["category", "key", "value"]
            }
        },
        {
            "name": "get_preferences",
            "description": "Retrieve stored preferences, optionally filtered by category and project.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Optional category filter"},
                    "project_id": {"type": "string", "description": "Optional project ID filter"}
                }
            }
        },
        {
            "name": "search_preferences",
            "description": "Search preferences using keyword search across category, key, value, and tags.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Keyword to search for"},
                    "project_id": {"type": "string", "description": "Optional project ID filter"}
                },
                "required": ["query"]
            }
        },
        {
            "name": "delete_preference",
            "description": "Delete a specific coding preference from the database.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Category name"},
                    "key": {"type": "string", "description": "Key name"},
                    "project_id": {"type": "string", "description": "Project ID (default: 'global')"}
                },
                "required": ["category", "key"]
            }
        },
        {
            "name": "export_preferences",
            "description": "Export the entire SQLite database as a JSON list for backup.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        }
    ]
    send_response(request_id, {"tools": tools})

def handle_call_tool(request_id, params):
    name = params.get("name")
    args = params.get("arguments", {})
    
    try:
        if name == "store_preference":
            value = args.get("value")
            if not isinstance(value, str) or len(value) > 5000:
                return send_response(request_id, error={
                    "code": -32602, 
                    "message": "Invalid params: 'value' must be a string <= 5000 characters."
                })
            
            res = storage.store(
                category=args.get("category"),
                key=args.get("key"),
                value=value,
                project_id=args.get("project_id", "global"),
                tags=args.get("tags", []),
                priority=args.get("priority", 0)
            )
            send_response(request_id, {"content": [{"type": "text", "text": json.dumps(res)}]})
            
        elif name == "get_preferences":
            res = storage.get_all(
                category=args.get("category"),
                project_id=args.get("project_id")
            )
            send_response(request_id, {"content": [{"type": "text", "text": json.dumps(res)}]})
            
        elif name == "search_preferences":
            res = storage.search(
                query=args.get("query"),
                project_id=args.get("project_id")
            )
            send_response(request_id, {"content": [{"type": "text", "text": json.dumps(res)}]})
            
        elif name == "delete_preference":
            res = storage.delete(
                category=args.get("category"),
                key=args.get("key"),
                project_id=args.get("project_id", "global")
            )
            send_response(request_id, {"content": [{"type": "text", "text": json.dumps(res)}]})
            
        elif name == "export_preferences":
            res = storage.export()
            send_response(request_id, {"content": [{"type": "text", "text": json.dumps(res)}]})
            
        else:
            send_response(request_id, error={"code": -32601, "message": f"Tool not found: {name}"})
    except Exception as e:
        logger.exception("Error calling tool")
        send_response(request_id, error={"code": -32000, "message": str(e)})

def main():
    logger.info("Preference MCP server V2 (SQLite) starting...")
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method")
            request_id = request.get("id")
            
            if method == "initialize":
                send_response(request_id, {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "coding-preference-server",
                        "version": "2.0.0"
                    }
                })
            elif method == "notifications/initialized":
                pass
            elif method == "tools/list":
                handle_list_tools(request_id)
            elif method == "tools/call":
                handle_call_tool(request_id, request.get("params", {}))
            elif method == "ping":
                send_response(request_id, "pong")
            else:
                if request_id is not None:
                    send_response(request_id, error={"code": -32601, "message": f"Method not found: {method}"})
        except json.JSONDecodeError:
            logger.error("Failed to decode JSON from stdin")
        except Exception as e:
            logger.exception("Unexpected error")

if __name__ == "__main__":
    main()
