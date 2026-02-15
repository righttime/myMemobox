import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from db import Base, engine

@pytest.mark.asyncio
async def test_full_note_link_cycle():
    # 1. Initialize DB
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 2. Create Note A
        resp_a = await ac.post("/api/v1/notes", json={"title": "Note A", "content": "Content A"})
        assert resp_a.status_code == 200
        note_a_id = resp_a.json()["id"]

        # 3. Create Note B with link to Note A
        resp_b = await ac.post("/api/v1/notes", json={"title": "Note B", "content": "Link to [[Note A]]"})
        assert resp_b.status_code == 200

        # 4. Fetch Note A and check backlinks
        resp_get_a = await ac.get(f"/api/v1/notes/{note_a_id}")
        assert resp_get_a.status_code == 200
        data_a = resp_get_a.json()
        
        backlinks = [nb["title"] for nb in data_a["backlinks"]]
        assert "Note B" in backlinks
        print("\n[SUCCESS] API Integration: Backlinks tracked.")

        # 5. Graph Check
        resp_graph = await ac.get("/api/v1/graph")
        graph_data = resp_graph.json()
        assert len(graph_data["nodes"]) >= 2
        assert len(graph_data["links"]) >= 1
        print("[SUCCESS] Graph Data: Connectivity verified.")
