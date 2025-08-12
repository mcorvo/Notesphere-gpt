from sqlmodel import SQLModel, Field
import uuid, time
from typing import Optional

class Note(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    title: Optional[str] = None
    content: str
    tags: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)
    source: str = Field(default="manual")

class MergedSummary(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    topic_key: str
    content: str
    source_note_ids: str
    created_at: float = Field(default_factory=time.time)
    model_version: Optional[str] = None

class MergeJob(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    topic_key: Optional[str] = None
    status: str = Field(default="pending")
    created_at: float = Field(default_factory=time.time)