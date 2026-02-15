import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from models import Note, Link, Folder, Tag
from parser import WikiLinkExtractor

class NoteService:
    @staticmethod
    async def get_note_by_title(db: AsyncSession, title: str) -> Note | None:
        if not title: return None
        # 태그 정보를 미리 불러와서 세션 충돌 방지
        result = await db.execute(
            select(Note)
            .where(Note.title == title.strip(), Note.is_deleted == False)
            .options(selectinload(Note.tags))
        )
        return result.scalars().first()

    @staticmethod
    async def create_or_update_note(db: AsyncSession, title: str, content: str, folder: str = "") -> Note:
        title = title.strip()
        folder = folder.strip() if folder else ""
        
        if folder:
            f_result = await db.execute(select(Folder).where(Folder.path == folder))
            if not f_result.scalars().first():
                db.add(Folder(path=folder))
                await db.flush()

        # 기존 노트 조회
        note = await NoteService.get_note_by_title(db, title)
        
        if note:
            note.content = content
            note.folder = folder
        else:
            note = Note(title=title, content=content, folder=folder)
            db.add(note)
        
        await db.flush()
        
        # [수정] 관계 필드 조작 전 로딩 보장
        await db.refresh(note, ["tags"])
        await NoteService.sync_links(db, note)
        await NoteService.sync_tags(db, note)
        
        await db.commit()
        
        # 최신 상태로 다시 조회하여 반환 (모든 관계 포함)
        final_note = await db.execute(
            select(Note).where(Note.id == note.id).options(selectinload(Note.tags))
        )
        return final_note.scalars().first()

    @staticmethod
    async def sync_tags(db: AsyncSession, note: Note):
        extracted_tag_names = WikiLinkExtractor.extract_tags(note.content)
        
        # [중요] 비동기 세션에서 관계 필드 초기화
        note.tags = []
        
        for name in extracted_tag_names:
            t_result = await db.execute(select(Tag).where(Tag.name == name))
            tag = t_result.scalars().first()
            if not tag:
                tag = Tag(name=name)
                db.add(tag)
                await db.flush()
            if tag not in note.tags:
                note.tags.append(tag)
        await db.flush()

    @staticmethod
    async def sync_links(db: AsyncSession, source_note: Note):
        await db.execute(delete(Link).where(Link.source_id == source_note.id))
        extracted_links = WikiLinkExtractor.extract_links(source_note.content)
        
        for target_title, alias in extracted_links:
            target_title = target_title.strip()
            if not target_title or target_title == source_note.title: continue
            
            t_result = await db.execute(select(Note).where(Note.title == target_title))
            target_note = t_result.scalars().first()
            
            if not target_note:
                target_note = Note(title=target_title, content="", folder="")
                db.add(target_note)
                await db.flush()
            
            db.add(Link(source_id=source_note.id, target_id=target_note.id, alias=alias))
        await db.flush()
