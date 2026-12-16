import sqlite3
import argparse
import sys
import json
import time
from pathlib import Path

# Database file will be created in data/knowledge/ subdirectory for better organization
DB_PATH = Path(__file__).parent.parent.parent / "data" / "knowledge" / "knowledge.db"


def get_connection():
    """Get a database connection, initializing if needed"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Check if table exists, create it if not
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge'")
        if not c.fetchone():
            # Using FTS5 for efficient text searching (FTS5 doesn't need schema)
            c.execute('''
                CREATE VIRTUAL TABLE knowledge
                USING fts5(source, content)
            ''')
            conn.commit()
            
        return conn
        
    except sqlite3.OperationalError as e:
        print(f"[ERROR] Failed to initialize database: {e}", file=sys.stderr)
        sys.exit(1)


def insert_record(source: str, content: str):
    """Insert a new extracted page into the database"""
    conn = get_connection()
    try:
        c = conn.cursor()
        # Use FTS5 match operator for full-text search capability
        c.execute(
            "INSERT INTO knowledge (source, content) VALUES (?, ?)",
            (source, content)
        )
        conn.commit()
        print(f"SUCCESS: Inserted {len(content)} characters from {source}")
    except sqlite3.IntegrityError as e:
        print(f"[ERROR] Integrity error when inserting: {e}", file=sys.stderr)
        raise
    finally:
        conn.close()


def search_records(query: str):
    """Search the database using FTS5 match, with LIKE fallback"""
    conn = get_connection()
    try:
        c = conn.cursor()
        try:
            # Try FTS5 match query first, ordered by relevance (rank)
            c.execute(
                "SELECT source, content FROM knowledge WHERE knowledge MATCH ? ORDER BY rank LIMIT 10",
                (query,)
            )
        except sqlite3.OperationalError:
            # Fallback to LIKE if FTS syntax is invalid (e.g. special characters in query)
            c.execute(
                "SELECT source, content FROM knowledge WHERE content LIKE ? LIMIT 10",
                (f"%{query}%",)
            )
        
        results = [{"source": row[0], "content": row[1]} for row in c.fetchall()]
        print(json.dumps(results))
    except Exception as e:
        print(f"[ERROR] Search failed: {e}", file=sys.stderr)
        print("[]")  # Return empty array on error
    finally:
        conn.close()


def init_db():
    """Explicitly initialize the database (for convenience)"""
    conn = sqlite3.connect(DB_PATH)
    try:
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge'")
        if not c.fetchone():
            c.execute('''
                CREATE VIRTUAL TABLE knowledge
                USING fts5(source, content)
            ''')
            conn.commit()
        print(f"Database initialized/validated at {DB_PATH}")
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="External Knowledge Database Manager")
    parser.add_argument("action", choices=["init", "insert", "search"], help="Action to perform")
    parser.add_argument("--source", type=str, help="Source of the text (e.g., image path)")
    parser.add_argument("--content", type=str, help="Text content to insert")
    parser.add_argument("--query", type=str, help="Search query")

    args = parser.parse_args()

    if args.action == "init":
        init_db()
    elif args.action == "insert":
        if not args.source or not args.content:
            print("ERROR: --source and --content are required for insert", file=sys.stderr)
            sys.exit(1)
        insert_record(args.source, args.content)
    elif args.action == "search":
        if not args.query:
            print("ERROR: --query is required for search", file=sys.stderr)
            sys.exit(1)
        search_records(args.query)


if __name__ == "__main__":
    main()
