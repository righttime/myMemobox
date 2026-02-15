import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from db import Base
from models import Note, Link
from services import NoteService

# Setup test database
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
engine = create_async_engine(TEST_DATABASE_URL)
TestingSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

@pytest_asyncio.fixture
async def db_session():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestingSessionLocal() as session:
        yield session
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.mark.asyncio
async def test_create_note_and_extract_links(db_session):
    # 1. Create a note with a link to a non-existent note
    note_a = await NoteService.create_or_update_note(
        db_session, "Note A", "This is [[Note B]]."
    )
    
    assert note_a.title == "Note A"
    
    # 2. Check if Note B was automatically created (Ghost Note)
    note_b = await NoteService.get_note_by_title(db_session, "Note B")
    assert note_b is not None
    assert note_b.content == ""
    
    # 3. Check if link exists
    from sqlalchemy import select
    result = await db_session.execute(select(Link).where(Link.source_id == note_a.id))
    links = result.scalars().all()
    assert len(links) == 1
    assert links[0].target_id == note_b.id

@pytest.mark.asyncio
async def test_link_alias(db_session):
    note_a = await NoteService.create_or_update_note(
        db_session, "Note A", "Go to [[Note B|My Best Friend]]."
    )
    from sqlalchemy import select
    result = await db_session.execute(select(Link).where(Link.source_id == note_a.id))
    link = result.scalars().first()
    assert link.alias == "My Best Friend"
