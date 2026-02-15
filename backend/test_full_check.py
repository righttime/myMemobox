import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from db import Base, engine

@pytest.mark.asyncio
async def test_full_logic():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Create note with folder and link
        resp = await ac.post("/api/v1/notes", json={
            "title": "Note A", "content": "Link [[Note B]]", "folder": "F1"
        })
        assert resp.status_code == 200
        
        # 2. Check link existence
        resp_graph = await ac.get("/api/v1/graph")
        graph = resp_graph.json()
        assert len(graph["nodes"]) == 2
        assert len(graph["links"]) == 1
        
        # 3. Delete note
        note_a_id = resp.json()["id"]
        resp_del = await ac.delete(f"/api/v1/notes/{note_a_id}")
        assert resp_del.status_code == 200
        
        # 4. Final check
        resp_list = await ac.get("/api/v1/notes")
        assert len(resp_list.json()) == 1 # Only Note B remains
