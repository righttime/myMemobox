import uuid
from datetime import datetime
from sqlalchemy import String, Text, ForeignKey, Boolean, DateTime, JSON, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db import Base

# Note와 Tag를 연결하는 연결 테이블
note_tags = Table(
    "note_tags",
    Base.metadata,
    Column("note_id", ForeignKey("notes.id"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id"), primary_key=True),
)

class Note(Base):
    __tablename__ = "notes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    folder: Mapped[str] = mapped_column(String(255), default="", index=True)
    content: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(default=0) # 추가된 순서 필드
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    outgoing_links: Mapped[list["Link"]] = relationship(
        "Link", foreign_keys="[Link.source_id]", back_populates="source_note"
    )
    incoming_links: Mapped[list["Link"]] = relationship(
        "Link", foreign_keys="[Link.target_id]", back_populates="target_note"
    )
    tags: Mapped[list["Tag"]] = relationship(
        "Tag", secondary=note_tags, back_populates="notes", lazy="selectin"
    )

class Tag(Base):
    __tablename__ = "tags"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    
    notes: Mapped[list["Note"]] = relationship(
        "Note", secondary=note_tags, back_populates="tags"
    )

class Link(Base):
    __tablename__ = "links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("notes.id"), index=True)
    target_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("notes.id"), index=True)
    alias: Mapped[str | None] = mapped_column(String(255))

    source_note: Mapped["Note"] = relationship("Note", foreign_keys=[source_id], back_populates="outgoing_links")
    target_note: Mapped["Note"] = relationship("Note", foreign_keys=[target_id], back_populates="incoming_links")

class Folder(Base):
    __tablename__ = "folders"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    path: Mapped[str] = mapped_column(String(255), unique=True, index=True)
