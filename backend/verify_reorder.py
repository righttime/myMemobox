import asyncio
from httpx import AsyncClient, ASGITransport
from main import app
from db import Base, engine

async def verify_reorder_logic():
    # 1. DB 초기화
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 2. 노트 2개 생성 (A가 B보다 나중에 생성됨)
        await ac.post("/api/v1/notes", json={"title": "Note_First", "content": "1", "folder": ""})
        await ac.post("/api/v1/notes", json={"title": "Note_Second", "content": "2", "folder": ""})
        
        # 3. 기본 정렬 확인 (최신순이므로 Second, First 순서일 것)
        r1 = await ac.get("/api/v1/notes")
        titles1 = [n["title"] for n in r1.json()]
        print(f"Initial Order: {titles1}")

        # 4. First의 position을 10으로, Second를 20으로 수동 조정
        note_first_id = next(n["id"] for n in r1.json() if n["title"] == "Note_First")
        note_second_id = next(n["id"] for n in r1.json() if n["title"] == "Note_Second")
        
        await ac.patch(f"/api/v1/notes/{note_first_id}", params={"position": 10})
        await ac.patch(f"/api/v1/notes/{note_second_id}", params={"position": 5}) # Second를 앞으로 보냄
        
        # 5. 재조정된 정렬 확인 (Second(5), First(10) 순서여야 함)
        r2 = await ac.get("/api/v1/notes")
        titles2 = [n["title"] for n in r2.json()]
        print(f"Reordered Order: {titles2}")
        
        if titles2[0] == "Note_Second" and titles2[1] == "Note_First":
            print("REORDER_LOGIC_PASS")
        else:
            print("REORDER_LOGIC_FAIL")

if __name__ == "__main__":
    asyncio.run(verify_reorder_logic())
