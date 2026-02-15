import asyncio
from httpx import AsyncClient, ASGITransport
from main import app
from db import Base, engine

async def verify_folder_delete():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. 폴더와 노트 생성
        f_resp = await ac.post("/api/v1/folders", json={"path": "Trash"})
        folder_id = f_resp.json()["id"]
        await ac.post("/api/v1/notes", json={"title": "TrashNote", "content": "bye", "folder": "Trash"})
        
        # 2. 삭제 전 확인
        n_list = await ac.get("/api/v1/notes")
        assert len(n_list.json()) == 1
        
        # 3. 폴더 삭제
        del_resp = await ac.delete(f"/api/v1/folders/{folder_id}")
        assert del_resp.status_code == 200
        
        # 4. 삭제 후 확인
        n_list_after = await ac.get("/api/v1/notes")
        f_list_after = await ac.get("/api/v1/folders")
        assert len(n_list_after.json()) == 0
        assert len(f_list_after.json()) == 0
        print("FOLDER_DELETE_LOGIC_OK")

if __name__ == "__main__":
    asyncio.run(verify_folder_delete())
