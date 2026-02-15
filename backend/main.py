from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from typing import List
import uuid
import re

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

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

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
        query = query.where((Note.title.ilike(f"%{q}%")) | (Note.content.ilike(f"%{q}%")))
    result = await db.execute(query.order_by(Note.updated_at.desc()))
    notes = result.scalars().all()
    
    # [수정] 수동 매핑으로 지연 로딩 방지
    return [
        {
            "id": n.id, "title": n.title, "folder": n.folder, "updated_at": n.updated_at,
            "tags": [{"name": t.name} for t in n.tags]
        } for n in notes
    ]

@app.get("/api/v1/notes/{note_id}", response_model=schemas.NoteDetail)
async def get_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Note).where(Note.id == note_id).options(selectinload(Note.tags))
    )
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    
    # 백링크 조회
    backlink_query = select(Note).join(Link, Link.source_id == Note.id).where(Link.target_id == note_id)
    backlinks_result = await db.execute(backlink_query)
    source_notes = backlinks_result.scalars().all()
    
    def get_context(content, title):
        pattern = rf"\[\[{re.escape(title)}(\|.*?)?\]\]"
        match = re.search(pattern, content, re.IGNORECASE)
        if not match: return ""
        start, end = max(0, match.start()-40), min(len(content), match.end()+40)
        return ("..." if start > 0 else "") + content[start:end].replace("\n", " ") + ("..." if end < len(content) else "")

    backlinks = [{"id": s.id, "title": s.title, "context": get_context(s.content, note.title)} for s in source_notes]
    
    # [수정] 안전한 딕셔너리 반환
    return {
        "id": note.id, "title": note.title, "content": note.content, "folder": note.folder,
        "created_at": note.created_at, "updated_at": note.updated_at,
        "tags": [{"name": t.name} for t in note.tags],
        "backlinks": backlinks
    }

@app.post("/api/v1/notes", response_model=schemas.NoteDetail)
async def create_or_update_note(note_data: schemas.NoteCreate, db: AsyncSession = Depends(get_db)):
    note = await NoteService.create_or_update_note(db, note_data.title, note_data.content, note_data.folder or "")
    # 상세 조회 로직 재사용
    return await get_note(note.id, db)

@app.delete("/api/v1/notes/{note_id}")
async def delete_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalars().first()
    if not note: raise HTTPException(status_code=404, detail="Note not found")
    await db.execute(delete(Link).where((Link.source_id == note_id) | (Link.target_id == note_id)))
    await db.delete(note)
    await db.commit()
    return {"success": True}

@app.get("/api/v1/graph", response_model=schemas.GraphData)
async def get_graph(db: AsyncSession = Depends(get_db)):
    notes_result = await db.execute(select(Note).where(Note.is_deleted == False).options(selectinload(Note.tags)))
    links_result = await db.execute(select(Link))
    notes = notes_result.scalars().all()
    return {
        "nodes": [{"id": str(n.id), "label": n.title, "tags": [t.name for t in n.tags]} for n in notes],
        "links": [{"source": str(l.source_id), "target": str(l.target_id)} for l in links_result.scalars().all()]
    }

@app.get("/health")
async def health_check(): return {"status": "healthy"}
