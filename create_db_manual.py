import sqlite3
import os
import json
from datetime import datetime

DB_FILE = ".chainlit/chainlit.db"

# Ensure the directory exists
os.makedirs(".chainlit", exist_ok=True)

# Delete old corrupt DB if it exists
if os.path.exists(DB_FILE):
    os.remove(DB_FILE)
    print(f"🗑️  Deleted old {DB_FILE}")

print(f"🔨 Creating new database at {DB_FILE}...")

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

# --- 1. CREATE TABLES (SQLite Compatible) ---

# Users Table
cursor.execute("""
CREATE TABLE users (
    "id" TEXT PRIMARY KEY,
    "identifier" TEXT NOT NULL UNIQUE,
    "metadata" TEXT NOT NULL,
    "createdAt" TEXT
);
""")

# Threads Table
cursor.execute("""
CREATE TABLE threads (
    "id" TEXT PRIMARY KEY,
    "createdAt" TEXT,
    "name" TEXT,
    "userId" TEXT,
    "userIdentifier" TEXT,
    "tags" TEXT,
    "metadata" TEXT,
    FOREIGN KEY ("userId") REFERENCES users("id") ON DELETE CASCADE
);
""")

# Steps Table (Stores messages)
cursor.execute("""
CREATE TABLE steps (
    "id" TEXT PRIMARY KEY,
    "name" TEXT NOT NULL,
    "type" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "parentId" TEXT,
    "streaming" BOOLEAN NOT NULL,
    "waitForAnswer" BOOLEAN,
    "isError" BOOLEAN,
    "metadata" TEXT,
    "tags" TEXT,
    "input" TEXT,
    "output" TEXT,
    "createdAt" TEXT,
    "command" TEXT,
    "start" TEXT,
    "end" TEXT,
    "generation" TEXT,
    "showInput" TEXT,
    "language" TEXT,
    "indent" INTEGER,
    "defaultOpen" BOOLEAN,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);
""")

# Elements Table (Images/Files)
cursor.execute("""
CREATE TABLE elements (
    "id" TEXT PRIMARY KEY,
    "threadId" TEXT,
    "type" TEXT,
    "url" TEXT,
    "chainlitKey" TEXT,
    "name" TEXT NOT NULL,
    "display" TEXT,
    "objectKey" TEXT,
    "size" TEXT,
    "page" INTEGER,
    "language" TEXT,
    "forId" TEXT,
    "mime" TEXT,
    "props" TEXT,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);
""")

# Feedbacks Table
cursor.execute("""
CREATE TABLE feedbacks (
    "id" TEXT PRIMARY KEY,
    "forId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "value" INTEGER NOT NULL,
    "comment" TEXT,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);
""")

print("✅ Tables created successfully.")

# --- 2. CREATE ADMIN USER MANUALLY ---
# This fixes the "User not found" error immediately
admin_id = "admin_user_id_123"
admin_identifier = "admin"
created_at = datetime.now().isoformat()
metadata = json.dumps({"role": "admin", "provider": "credentials"})

cursor.execute(
    'INSERT INTO users ("id", "identifier", "metadata", "createdAt") VALUES (?, ?, ?, ?)',
    (admin_id, admin_identifier, metadata, created_at)
)

print(f"👤 Admin user created manually (ID: {admin_identifier})")

conn.commit()
conn.close()

print("\n🚀 Database is ready! You can now run your Chainlit app.")