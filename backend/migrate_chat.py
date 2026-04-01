#!/usr/bin/env python
"""
Migration script to add chat_messages table to SQLite
"""
import sqlite3
import os

DB_PATH = "studyplanner.db"

def migrate():
    """Add chat_messages table if it doesn't exist"""
    if not os.path.exists(DB_PATH):
        print(f"❌ Database not found: {DB_PATH}")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'")
        if cursor.fetchone():
            print("✓ chat_messages table already exists")
            conn.close()
            return
        
        # Create chat_messages table
        cursor.execute("""
            CREATE TABLE chat_messages (
                id CHAR(32) PRIMARY KEY,
                user_id CHAR(32) NOT NULL,
                schedule_id CHAR(32),
                user_message TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (schedule_id) REFERENCES course_schedules(id) ON DELETE SET NULL
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX idx_chat_user_id ON chat_messages(user_id)")
        cursor.execute("CREATE INDEX idx_chat_created_at ON chat_messages(created_at)")
        
        conn.commit()
        print("✓ chat_messages table created successfully")
        conn.close()
        
    except Exception as e:
        print(f"❌ Migration error: {e}")

if __name__ == "__main__":
    migrate()
