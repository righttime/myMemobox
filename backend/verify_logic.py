import asyncio
from httpx import AsyncClient, ASGITransport
from main import app
from db import Base, engine

async def verify_logic():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Create Folder
        f_resp = await ac.post("/api/v1/folders", json={"path": "Work"})
        assert f_resp.status_code == 200
        
        # 2. Create Note in Folder with Link
        n_resp = await ac.post("/api/v1/notes", json={
            "title": "A", "content": "Link [[B]]", "folder": "Work"
        })
        assert n_resp.status_code == 200
        
        # 3. Check if B was auto-created and Edge exists
        g_resp = await ac.get("/api/v1/graph")
        graph = g_resp.json()
        assert len(graph["nodes"]) == 2
        assert len(graph["links"]) == 1
        print("LOGIC_OK")

if __name__ == "__main__":
    asyncio.run(verify_logic())
