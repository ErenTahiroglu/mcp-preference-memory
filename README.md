# AI Coding Preference Memory (MCP V2)

A robust Model Context Protocol (MCP) server that provides a persistent, project-scoped memory for AI assistants. This system allows LLMs to remember your coding style, architectural preferences, and technical stack choices across sessions.

## 🚀 Version 2.0.0 Enhancements

The system has been upgraded from a legacy JSON-based store to an industry-standard SQLite architecture.

- **SQLite Architecture:** High-performance persistence with Write-Ahead Logging (WAL) and `busy_timeout` management for concurrent access.
- **Project Scoping:** All preferences now support `project_id` (default: `global`), ensuring isolation between different projects while maintaining a shared knowledge base.
- **Zero-Loss Migration:** Automatically detects legacy `preferences.json` files, migrates them to the SQLite database, and creates timestamped backups.
- **Strict Validation:** Enforces data integrity with a 5000-character limit on preference values, returning standard JSON-RPC error codes on violation.
- **Enhanced Search:** Leverages SQLite's JSON1 extension for precise keyword matching within JSON-formatted tag lists.
- **Lifecycle Tools:** New tools for deleting specific preferences and exporting the entire database for audit or backup.

## 🛠 Features & Tools

- `store_preference`: Save coding patterns with metadata (category, project_id, tags, priority).
- `get_preferences`: Retrieve scoped preferences for the current project.
- `search_preferences`: Keyword search across all fields including tags.
- `delete_preference`: Remove outdated or incorrect preferences.
- `export_preferences`: Dump all data for observability.

## ⚙️ Configuration

To use this server with an MCP client (like Claude Desktop or Cursor), add the following to your configuration file:

### Claude Desktop
Path: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "coding-preferences": {
      "command": "python3",
      "args": ["/Users/YOUR_USER/ai-preference-memory/src/server.py"],
      "env": {
        "PYTHONPATH": "/Users/YOUR_USER/ai-preference-memory/src"
      }
    }
  }
}
```

### Cursor
Add a new MCP server in Cursor settings:
- **Name:** Coding Preferences
- **Type:** command
- **Command:** `python3 /absolute/path/to/ai-preference-memory/src/server.py`

## 🔒 Security & Data Integrity

- Database files (`.db`, `.db-wal`) and legacy backups (`.bak`) are excluded from version control to prevent data leaks.
- All communications are handled via standard JSON-RPC over `stdin`/`stdout`.
- Internal logs are routed to `stderr` to maintain clean protocol communication.
