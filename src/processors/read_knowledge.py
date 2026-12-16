#!/usr/bin/env python3
"""
Script to read and query the knowledge database.
Can be run from command line or imported as a module.

Usage:
    python src/processors/read_knowledge.py --help
    
Commands:
    - init            : Initialize/validate database schema
    - list            : List all records in the database
    - search          : Search for keywords (like tools.ts search)
    - count           : Show total number of records
    - show-sqlite     : Display current SQLite version and table info
"""

import sqlite3
import argparse
import json
import sys
import os
from pathlib import Path


# Database path at project root in data/knowledge/ subdirectory
DB_PATH = Path(__file__).parent.parent.parent / "data" / "knowledge" / "knowledge.db"


def get_connection():
    """Get a database connection"""
    try:
        conn = sqlite3.connect(DB_PATH)
        return conn
    except Exception as e:
        print(f"[ERROR] Failed to connect to database: {e}", file=sys.stderr)
        raise


def init_db():
    """Initialize/validate the database schema"""
    conn = get_connection()
    try:
        c = conn.cursor()
        # Check if table exists, create it if not
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge'")
        if not c.fetchone():
            print(f"Creating knowledge table with FTS5 at {DB_PATH}")
            c.execute('''CREATE VIRTUAL TABLE knowledge USING fts5(source, content)''')
            conn.commit()
        
        # Check schema info
        c.execute("PRAGMA table_info(knowledge)")
        columns = c.fetchall()
        print("\nDatabase Schema:")
        print("-" * 60)
        for col in columns:
            print(f"  {col[1]:20} {col[2]}")
        
        # Get SQLite version and info
        c.execute("SELECT sqlite_version(), 'version' FROM sqlite_master LIMIT 1")
        result = c.fetchone()
        print(f"\nSQLite Version: {result[0] if result else 'N/A'}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to initialize database: {e}", file=sys.stderr)
        raise


def list_records(limit=10):
    """List all records in the database"""
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT source, content FROM knowledge ORDER BY rowid")
        rows = c.fetchall()[:limit]
        
        if not rows:
            print("No records found in the database.")
            return
        
        print(f"\nFirst {len(rows)} records:\n")
        print("-" * 80)
        for i, (source, content) in enumerate(rows, 1):
            print(f"[{i}] Source: {source}")
            print(f"    Content preview: {content[:200]}...")  # Show first 200 chars
            print("-" * 80)
        
        conn.close()
        return rows
        
    except Exception as e:
        print(f"[ERROR] Failed to list records: {e}", file=sys.stderr)
        raise


def search_records(query: str, limit=10):
    """Search the database using FTS5 match"""
    conn = get_connection()
    try:
        c = conn.cursor()
        try:
            # Try FTS5 match query first, ordered by relevance
            c.execute(
                "SELECT source, content FROM knowledge WHERE knowledge MATCH ? ORDER BY rank DESC LIMIT ?",
                (query, limit)
            )
        except sqlite3.OperationalError:
            # Fallback to LIKE if FTS syntax is invalid
            c.execute(
                "SELECT source, content FROM knowledge WHERE content LIKE ? LIMIT ?",
                (f"%{query}%", limit)
            )
        
        results = []
        for row in c.fetchall():
            results.append({
                "source": row[0],
                "content": row[1]
            })
        
        if not results:
            print(f"No matches found in the database for \"{query}\".")
            return
        
        print(f"\nFound {len(results)} matching pages:\n")
        print("-" * 80)
        for i, hit in enumerate(results, 1):
            print(f"[{i}] Source: {hit['source']}")
            # Truncate very long content for display
            preview = hit['content'][:500].replace('\n', ' ') + "..." if len(hit['content']) > 500 else hit['content']
            print(f"    Content: {preview}")
            print("-" * 80)
        
        # Return JSON for programmatic use (same format as tools.ts)
        return results
        
    except Exception as e:
        print(f"[ERROR] Search failed: {e}", file=sys.stderr)
        return []
    finally:
        conn.close()


def count_records():
    """Count total records in database"""
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM knowledge")
        count = c.fetchone()[0]
        print(f"Total records in database: {count}")
        return count
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Read and query the external knowledge database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Initialize/validate database schema
    python read_knowledge.py init
    
    # List all records (show first 10)
    python read_knowledge.py list
    
    # Count total records
    python read_knowledge.py count
    
    # Search for keywords
    python read_knowledge.py search --query "valuation metrics"
    
    # Show full SQLite info
    python read_knowledge.py show-sqlite
        """
    )
    parser.add_argument("action", choices=["init", "list", "search", "count", "show-sqlite"],
                       help="Action to perform")
    parser.add_argument("--query", type=str, help="Search query for search action")
    
    args = parser.parse_args()
    
    if args.action == "init":
        init_db()
    elif args.action == "list":
        list_records()
    elif args.action == "search":
        if not args.query:
            print("ERROR: --query is required for search action", file=sys.stderr)
            sys.exit(1)
        search_records(args.query)
    elif args.action == "count":
        count_records()
    elif args.action == "show-sqlite":
        conn = get_connection()
        try:
            c = conn.cursor()
            print(f"Database path: {DB_PATH}")
            print("-" * 80)
            
            # Database file info
            import os
            if os.path.exists(DB_PATH):
                size_kb = os.path.getsize(DB_PATH) / 1024
                print(f"Database size: {size_kb:.2f} KB")
            else:
                print("Database file does not exist yet.")
            
            # Schema information
            c.execute("SELECT name, sql FROM sqlite_master WHERE type='table'")
            tables = c.fetchall()
            for table in tables:
                print(f"\nTable '{table[0]}':")
                if table[1]:
                    print(table[1])
            
            conn.close()
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
