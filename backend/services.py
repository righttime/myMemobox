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
        result = await db.execute(
            select(Note)
            .where(Note.title == title.strip(), Note.is_deleted == False)
            .options(selectinload(Note.tags))
        )
        return result.scalars().first()

    @staticmethod
    async def create_or_update_note(db: AsyncSession, title: str, content: str, folder: str = "", metadata: dict = None) -> Note:
        title = title.strip()
        folder = folder.strip() if folder else ""
        
        if folder:
            f_result = await db.execute(select(Folder).where(Folder.path == folder))
            if not f_result.scalars().first():
                db.add(Folder(path=folder))
                await db.flush()

        note = await NoteService.get_note_by_title(db, title)
        
        if note:
            note.content = content
            note.folder = folder
            if metadata is not None:
                note.metadata_json = metadata
        else:
            note = Note(title=title, content=content, folder=folder, metadata_json=metadata or {})
            db.add(note)
        
        await db.flush()
        await db.refresh(note, ["tags"])
        await NoteService.sync_links(db, note)
        await NoteService.sync_tags(db, note)
        
        await db.commit()
        
        result = await db.execute(
            select(Note).where(Note.id == note.id).options(selectinload(Note.tags))
        )
        return result.scalars().first()

    @staticmethod
    async def sync_tags(db: AsyncSession, note: Note):
        extracted_tag_names = WikiLinkExtractor.extract_tags(note.content)
        
        # 현재 노트의 태그들 가져오기
        current_tags = {t.name: t for t in note.tags}
        new_tags = []
        
        for name in extracted_tag_names:
            if name in current_tags:
                new_tags.append(current_tags[name])
            else:
                # 새 태그 조회 또는 생성
                t_result = await db.execute(select(Tag).where(Tag.name == name))
                tag = t_result.scalars().first()
                if not tag:
                    tag = Tag(name=name)
                    db.add(tag)
                    await db.flush()
                new_tags.append(tag)
        
        note.tags = new_tags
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
