import httpx
import json
import asyncio

async def test_ai_analyze():
    url = "http://127.0.0.1:8000/api/v1/ai/analyze"
    payload = {
        "content": "오늘은 2026년 2월 15일입니다. 제 이름은 김철수이고, 서울 강남구에서 맛있는 점심을 먹었습니다. 비용은 15000원이었습니다. 상태는 완료입니다."
    }
    
    print(f"Sending request to {url}...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30.0)
            print(f"Status Code: {response.status_code}")
            print("Response Body:")
            print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_ai_analyze())
