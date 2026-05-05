import sqlite3
from datetime import datetime
from typing import List, Dict

def init_db(db_path: str = "content_analysis.db"):
    """Initialize the database with required tables"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS content_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        publish_date TEXT,
        url TEXT,
        classification TEXT,
        summary TEXT,
        tags TEXT,
        vendor TEXT,
        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()

def store_in_database(items: List[Dict], state: dict, db_path: str = "content_analysis.db"):
    """Store processed items in local SQLite database"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    for item in items:
        cursor.execute("""
        INSERT INTO content_items (
            title, 
            publish_date, 
            url, 
            classification, 
            summary, 
            tags,
            vendor
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            item.get('title', ''),
            item.get('publish_date', ''),
            item.get('url', ''),
            item.get('classification', 'Not classified'),
            item.get('summary', ''),
            ','.join(item.get('tags', [])),
            state.get('vendor', 'unknown')
        ))
    
    conn.commit()
    conn.close()

def print_and_store_results(state: dict):
    """Print results to console and store in database"""
    # Initialize database
    init_db()
    
    # Print to console (your original format)
    for item in state["items"]:
        print(f"\n📘 {item['title']}")
        print(f"📅 {item['publish_date']}")
        print(f"🔗 {item['url']}")
        print(f"📝 {item['classification']}")
        print(f" {item['summary']}")
        print(f"🔖 {item['tags']}")
        print("-" * 80)
    
    # Store in database
    store_in_database(state["items"], state)
    print("\nResults stored in local database")
    