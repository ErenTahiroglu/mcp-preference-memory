import sqlite3
import json
import os
import logging
import time
from datetime import datetime

logger = logging.getLogger("preference-storage")

class PreferenceStorage:
    def __init__(self, db_path="preferences.db", old_json_path="preferences.json"):
        self.db_path = db_path
        self.old_json_path = old_json_path
        # check_same_thread=False is crucial for MCP's async nature
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_db()
        self._migrate_from_json()

    def _init_db(self):
        """Initialize database schema, WAL mode, and indexes."""
        with self.conn:
            # Enable WAL mode for better concurrency
            self.conn.execute("PRAGMA journal_mode=WAL")
            # Set busy timeout to handle concurrent writes
            self.conn.execute("PRAGMA busy_timeout=5000")
            
            # Create the primary preferences table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT DEFAULT 'global',
                    category TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    tags TEXT DEFAULT '[]', -- Stored as JSON string
                    priority INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(project_id, category, key)
                )
            """)
            
            # Create index for optimized lookups by project and category
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_project_category ON preferences(project_id, category)")

    def _migrate_from_json(self):
        """Migrate data from legacy preferences.json to SQLite if db is empty."""
        if not os.path.exists(self.old_json_path):
            return

        # Check if the database is already populated
        cursor = self.conn.cursor()
        cursor.execute("SELECT count(*) FROM preferences")
        if cursor.fetchone()[0] > 0:
            return

        logger.info(f"Starting migration from {self.old_json_path}...")
        try:
            with open(self.old_json_path, "r") as f:
                old_data = json.load(f)
            
            with self.conn:
                for item in old_data:
                    # Note: tags and priority will use their DEFAULT values from schema
                    self.conn.execute("""
                        INSERT OR IGNORE INTO preferences (category, key, value, project_id)
                        VALUES (?, ?, ?, 'global')
                    """, (item.get("category"), item.get("key"), item.get("value")))
            
            # Backup the old file with a timestamp to prevent repeated migration and collisions
            backup_path = f"{self.old_json_path}.{int(time.time())}.bak"
            os.rename(self.old_json_path, backup_path)
            logger.info(f"Migration completed successfully. Legacy file backed up to {backup_path}")
        except Exception as e:
            logger.error(f"Migration failed: {e}")

    def store(self, category, key, value, project_id='global', tags=None, priority=0):
        """Store or update a preference with rich metadata."""
        tags_json = json.dumps(tags if tags else [])
        with self.conn:
            self.conn.execute("""
                INSERT INTO preferences (project_id, category, key, value, tags, priority, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(project_id, category, key) DO UPDATE SET
                    value=excluded.value,
                    tags=excluded.tags,
                    priority=excluded.priority,
                    updated_at=CURRENT_TIMESTAMP
            """, (project_id, category, key, value, tags_json, priority))
        
        return {"status": "success", "message": f"Preference '{key}' in category '{category}' (Project: {project_id}) stored."}

    def get_all(self, category=None, project_id=None):
        """Retrieve preferences filtered by category and/or project scope."""
        query = "SELECT project_id, category, key, value, tags, priority, updated_at FROM preferences WHERE 1=1"
        params = []
        
        if category:
            query += " AND category = ?"
            params.append(category)
        if project_id:
            query += " AND (project_id = ? OR project_id = 'global')"
            params.append(project_id)
            
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [
            {
                "project_id": r[0],
                "category": r[1],
                "key": r[2],
                "value": r[3],
                "tags": json.loads(r[4]),
                "priority": r[5],
                "updated_at": r[6]
            } for r in rows
        ]

    def delete(self, category, key, project_id='global'):
        """Delete a specific preference."""
        with self.conn:
            cursor = self.conn.execute("""
                DELETE FROM preferences 
                WHERE category = ? AND key = ? AND project_id = ?
            """, (category, key, project_id))
            
            if cursor.rowcount > 0:
                return {"status": "success", "message": f"Deleted preference '{key}' from '{category}' in project '{project_id}'."}
            else:
                return {"status": "error", "message": "Preference not found."}

    def search(self, query, project_id=None):
        """Search preferences using SQL LIKE and JSON1 for tags."""
        search_query = f"%{query}%"
        sql = """
            SELECT project_id, category, key, value, tags, priority, updated_at 
            FROM preferences 
            WHERE (
                category LIKE ? OR 
                key LIKE ? OR 
                value LIKE ? OR
                EXISTS (SELECT 1 FROM json_each(tags) WHERE value LIKE ?)
            )
        """
        params = [search_query, search_query, search_query, search_query]
        
        if project_id:
            sql += " AND (project_id = ? OR project_id = 'global')"
            params.append(project_id)
            
        cursor = self.conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        
        return [
            {
                "project_id": r[0],
                "category": r[1],
                "key": r[2],
                "value": r[3],
                "tags": json.loads(r[4]),
                "priority": r[5],
                "updated_at": r[6]
            } for r in rows
        ]

    def export(self):
        """Export the entire database to a JSON-compatible format for observability."""
        return self.get_all()
