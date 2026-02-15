import asyncio
import sqlite3
import os
from httpx import AsyncClient, ASGITransport
from main import app

async def diagnostic():
    print("--- 1. DB CHECK ---")
    db_path = "web_obsidian.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"Tables: {tables}")
        conn.close()
    else:
        print("No DB file.")

    print("--- 2. API CHECK ---")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        h = await ac.get("/health")
        print(f"Health: {h.status_code}")
        f = await ac.get("/api/v1/folders")
        print(f"Folders: {f.status_code}")
        n = await ac.get("/api/v1/notes")
        print(f"Notes: {n.status_code}")

if __name__ == "__main__":
    asyncio.run(diagnostic())
