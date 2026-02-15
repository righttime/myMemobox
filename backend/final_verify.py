import asyncio
import httpx

async def reset_and_verify():
    url = "http://localhost:8000/api/v1"
    async with httpx.AsyncClient() as client:
        # 1. Reset Database
        try:
            r = await client.post(f"{url}/system/reset")
            print(f"RESET_STATUS: {r.status_code}")
        except Exception as e:
            print(f"RESET_ERROR: {e}")
            return

        # 2. Verify Search & Tagging via API
        # Create a note with tag and content
        await client.post(f"{url}/notes", json={
            "title": "SearchTest",
            "content": "Secret key is #Obsidian",
            "folder": ""
        })
        
        # Search by content
        s = await client.get(f"{url}/notes", params={"q": "Secret"})
        results = s.json()
        if any(n['title'] == 'SearchTest' for n in results):
            print("SEARCH_FUNCTION: PASS")
        else:
            print("SEARCH_FUNCTION: FAIL")

        # Verify Tags in note
        n_id = next(n['id'] for n in results if n['title'] == 'SearchTest')
        n = await client.get(f"{url}/notes/{n_id}")
        note_data = n.json()
        if any(t['name'] == 'Obsidian' for t in note_data['tags']):
            print("TAG_FUNCTION: PASS")
        else:
            print("TAG_FUNCTION: FAIL")

if __name__ == "__main__":
    asyncio.run(reset_and_verify())
