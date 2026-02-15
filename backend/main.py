from fastapi import FastAPI, Depends, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
import re
import os
import json
import zipfile
import io
import urllib.parse
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False
    print("WARNING: 'google-genai' package not found. AI features will be disabled.")
    print("Please run: pip install google-genai")

from db import get_db, engine, Base
from models import Note, Link, Folder, Tag
from services import NoteService
import schemas

app = FastAPI(title="Web Obsidian API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gemini API 설정 (최신 SDK 방식)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
client = None
print(f"DEBUG: HAS_GENAI = {HAS_GENAI}")
print(f"DEBUG: GEMINI_API_KEY Found = {bool(GEMINI_API_KEY)}")

if GEMINI_API_KEY and HAS_GENAI:
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        print("DEBUG: AI Client successfully initialized")
    except Exception as e:
        print(f"DEBUG: Failed to initialize AI Client: {e}")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/api/v1/system/reset")
async def reset_database(db: AsyncSession = Depends(get_db)):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    return {"status": "Database fully reset"}

@app.get("/api/v1/folders", response_model=List[schemas.FolderSimple])
async def list_folders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Folder))
    return result.scalars().all()

@app.post("/api/v1/folders", response_model=schemas.FolderSimple)
async def create_folder(folder_data: schemas.FolderBase, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Folder).where(Folder.path == folder_data.path))
    existing = result.scalars().first()
    if existing: return existing
    new_folder = Folder(path=folder_data.path)
    db.add(new_folder)
    await db.commit()
    await db.refresh(new_folder)
    return new_folder

@app.delete("/api/v1/folders/{folder_id}")
async def delete_folder(folder_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete
    result = await db.execute(select(Folder).where(Folder.id == folder_id))
    folder = result.scalars().first()
    if not folder: raise HTTPException(status_code=404, detail="Folder not found")
    notes_result = await db.execute(select(Note).where(Note.folder.like(f"{folder.path}%")))
    for note in notes_result.scalars().all():
        await db.execute(delete(Link).where((Link.source_id == note.id) | (Link.target_id == note.id)))
        await db.delete(note)
    await db.delete(folder)
    await db.commit()
    return {"success": True}

@app.get("/api/v1/notes", response_model=List[schemas.NoteSimple])
async def list_notes(q: str = None, db: AsyncSession = Depends(get_db)):
    query = select(Note).where(Note.is_deleted == False).options(selectinload(Note.tags))
    if q:
        if q.startswith("#"):
            tag_name = q[1:]
            query = query.join(Note.tags).where(Tag.name == tag_name)
        else:
            query = query.where((Note.title.ilike(f"%{q}%")) | (Note.content.ilike(f"%{q}%")))
    
    result = await db.execute(query.order_by(Note.position.asc(), Note.updated_at.desc()))
    notes = result.scalars().all()
    return [{"id": n.id, "title": n.title, "folder": n.folder, "position": n.position, "updated_at": n.updated_at, "tags": [{"name": t.name} for t in n.tags]} for n in notes]

@app.get("/api/v1/notes/{note_id}", response_model=schemas.NoteDetail)
async def get_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id).options(selectinload(Note.tags)))
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    
    backlink_query = select(Note).join(Link, Link.source_id == Note.id).where(Link.target_id == note_id)
    source_notes = (await db.execute(backlink_query)).scalars().all()
    
    def get_context(c, t):
        m = re.search(rf"\[\[{re.escape(t)}\]\]", c, re.I)
        if not m: return ""
        s, e = max(0, m.start()-40), min(len(c), m.end()+40)
        return c[s:e].replace("\n", " ")

    return {
        "id": note.id, "title": note.title, "content": note.content, "folder": note.folder,
        "position": note.position, "metadata": note.metadata_json or {},
        "created_at": note.created_at, "updated_at": note.updated_at,
        "tags": [{"name": t.name} for t in note.tags],
        "backlinks": [{"id": s.id, "title": s.title, "context": get_context(s.content, note.title)} for s in source_notes],
        "unlinked_mentions": []
    }

@app.patch("/api/v1/notes/{note_id}")
async def patch_note(note_id: uuid.UUID, folder: str = None, position: int = None, metadata: dict = Body(None), db: AsyncSession = Depends(get_db)):
    from datetime import datetime
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    if folder is not None: note.folder = folder
    if position is not None: note.position = position
    if metadata is not None: note.metadata_json = metadata
    note.updated_at = datetime.utcnow()
    await db.commit()
    return {"success": True}

@app.post("/api/v1/notes", response_model=schemas.NoteDetail)
async def create_or_update_note(note_data: schemas.NoteCreate, db: AsyncSession = Depends(get_db)):
    note = await NoteService.create_or_update_note(
        db, note_data.title, note_data.content, note_data.folder or "", note_data.metadata
    )
    return await get_note(note.id, db)

@app.delete("/api/v1/notes/{note_id}")
async def delete_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    note.is_deleted = True
    await db.commit()
    return {"success": True}

@app.post("/api/v1/ai/analyze")
async def analyze_content(payload: dict = Body(...)):
    print(f"DEBUG: Received AI Analyze Request. Payload keys: {list(payload.keys())}")
    content = payload.get("content", "")
    print(f"DEBUG: Content length: {len(content)}")
    
    if not content or not client:
        print(f"DEBUG: Aborting. Content exists: {bool(content)}, Client exists: {bool(client)}")
        return {"metadata": {}, "error": "Content is empty or AI client not initialized"}
    
    try:
        # 사용 가능한 모델 목록에서 실제로 작동하는 모델 이름 가져오기
        active_model = "models/gemini-2.0-flash" # 기본값 (사용자 지정)
        if client:
            try:
                available_models = [m.name for m in client.models.list()]
                print(f"DEBUG: Available models: {available_models}")
                
                # 우선순위: gemini-2.5-flash -> 1.5-flash -> pro
                priority_targets = ["gemini-2.5-flash", "gemini-1.5-flash", "gemini-pro"]
                for target in priority_targets:
                    match = next((m for m in available_models if target in m), None)
                    if match:
                        active_model = match
                        break
            except Exception as le:
                print(f"DEBUG: Model list error: {le}")

        print(f"DEBUG: Selected active model: {active_model}")
        
        prompt = f"Extract meaningful metadata from the following text as a JSON object. Return ONLY valid JSON. Focus on key attributes like status, topic, person, date, or category. If no clear metadata found, return an empty object {{}}. Text: {content}"
        
        response = client.models.generate_content(
            model=active_model,
            contents=prompt
        )
        
        text_response = response.text.strip()
        print(f"DEBUG: Gemini raw response: {text_response}")
        
        if "```json" in text_response:
            text_response = text_response.split("```json")[1].split("```")[0].strip()
        elif "```" in text_response:
            text_response = text_response.split("```")[1].split("```")[0].strip()
            
        metadata = json.loads(text_response)
        print(f"DEBUG: Parsed metadata: {metadata}")
        return {"metadata": metadata}
    except Exception as e:
        print(f"DEBUG: AI Analysis Exception: {e}")
        return {"metadata": {}, "error": str(e)}

@app.get("/api/v1/graph", response_model=schemas.GraphData)
async def get_graph(note_id: uuid.UUID = None, db: AsyncSession = Depends(get_db)):
    notes_query = select(Note).where(Note.is_deleted == False).options(selectinload(Note.tags))
    notes = (await db.execute(notes_query)).scalars().all()
    links = (await db.execute(select(Link))).scalars().all()
    nodes = []
    edges = []
    for n in notes:
        nodes.append({"id": str(n.id), "label": n.title, "tags": [t.name for t in n.tags], "type": "note"})
        for t in n.tags:
            edges.append({"source": str(n.id), "target": f"tag:{t.name}"})
    unique_tags = set()
    for n in notes:
        for t in n.tags: unique_tags.add(t.name)
    for tag_name in unique_tags:
        nodes.append({"id": f"tag:{tag_name}", "label": f"#{tag_name}", "tags": [], "type": "tag"})
    for l in links:
        edges.append({"source": str(l.source_id), "target": str(l.target_id)})
    if note_id:
        target_id = str(note_id)
        relevant_edges = [e for e in edges if e["source"] == target_id or e["target"] == target_id]
        relevant_node_ids = {target_id} | {e["source"] for e in relevant_edges} | {e["target"] for e in relevant_edges}
        nodes = [n for n in nodes if n["id"] in relevant_node_ids]
        edges = relevant_edges
    return {"nodes": nodes, "links": edges}

@app.get("/api/v1/system/export")
async def export_all_notes(db: AsyncSession = Depends(get_db)):
    notes = (await db.execute(select(Note).where(Note.is_deleted == False))).scalars().all()
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
        for note in notes:
            folder_path = note.folder.strip("/") if note.folder else ""
            file_name = f"{note.title}.md".replace("/", "_")
            full_path = f"{folder_path}/{file_name}" if folder_path else file_name
            frontmatter = "---\n"
            if note.metadata_json:
                for k, v in note.metadata_json.items(): frontmatter += f"{k}: {v}\n"
            frontmatter += "---\n\n"
            zip_file.writestr(full_path, frontmatter + (note.content or ""))
    zip_buffer.seek(0)
    return StreamingResponse(zip_buffer, media_type="application/x-zip-compressed", headers={"Content-Disposition": "attachment; filename=web_obsidian_export.zip"})

@app.get("/api/v1/notes/{note_id}/export")
async def export_single_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    frontmatter = "---\n"
    if note.metadata_json:
        for k, v in note.metadata_json.items(): frontmatter += f"{k}: {v}\n"
    frontmatter += "---\n\n"
    file_name = urllib.parse.quote(f"{note.title}.md")
    return StreamingResponse(io.BytesIO((frontmatter + (note.content or "")).encode()), media_type="text/markdown", headers={"Content-Disposition": f"attachment; filename={file_name}"})

@app.get("/api/v1/tags")
async def list_tags(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import func
    from models import note_tags
    query = select(Tag.id, Tag.name, func.count(note_tags.c.note_id).label("count")).join(note_tags).group_by(Tag.id).order_by(text("count DESC"))
    result = await db.execute(query)
    return [{"id": r.id, "name": r.name, "count": r.count} for r in result.all()]

@app.get("/api/v1/system/property-keys")
async def get_all_property_keys(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note.metadata_json).where(Note.is_deleted == False))
    keys = set()
    for meta in result.scalars().all():
        if meta: keys.update(meta.keys())
    return sorted(list(keys))

@app.get("/health")
async def health_check(): return {"status": "healthy"}
