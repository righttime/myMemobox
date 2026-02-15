from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional

class TagSimple(BaseModel):
    name: str
    model_config = ConfigDict(from_attributes=True)

class LinkBase(BaseModel):
    target_id: UUID
    alias: Optional[str] = None

class NoteBase(BaseModel):
    title: str
    content: str
    folder: Optional[str] = ""

class NoteCreate(NoteBase):
    pass

class NoteUpdate(NoteBase):
    pass

class FolderBase(BaseModel):
    path: str

class FolderSimple(FolderBase):
    id: UUID
    model_config = ConfigDict(from_attributes=True)

class NoteSimple(BaseModel):
    id: UUID
    title: str
    folder: Optional[str] = ""
    updated_at: datetime
    tags: List[TagSimple] = []
    model_config = ConfigDict(from_attributes=True)

class BacklinkItem(BaseModel):
    id: UUID
    title: str
    context: str 
    model_config = ConfigDict(from_attributes=True)

class NoteDetail(NoteBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    backlinks: List[BacklinkItem] = []
    tags: List[TagSimple] = []
    model_config = ConfigDict(from_attributes=True)

class GraphNode(BaseModel):
    id: str
    label: str
    tags: List[str] = [] # 그래프 시각화용 태그 추가

class GraphEdge(BaseModel):
    source: str
    target: str

class GraphData(BaseModel):
    nodes: List[GraphNode]
    links: List[GraphEdge]
