from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from sqlmodel import Session, select
from .database import engine, init_db
from .models import Note, MergeJob, MergedSummary
from .embeddings import compute_embedding, faiss_mgr
from .summarizer import simple_summarize
from .worker import worker_thread, STOP_WORKER

init_db()
worker_thread.start()

app = FastAPI(title="Notes CI Prototype")

class NoteCreate(BaseModel):
    title: Optional[str]
    content: str
    tags: Optional[List[str]] = None

class SearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 5

@app.post('/notes')
async def create_note(note: NoteCreate):
    n = Note(title=note.title, content=note.content, tags=','.join(note.tags) if note.tags else None)
    with Session(engine) as session:
        session.add(n)
        session.commit()
        session.refresh(n)
    emb = compute_embedding((n.title or '') + '\n' + n.content)
    faiss_mgr.upsert(n.id, emb)
    faiss_mgr.persist()
    return {"id": n.id}

@app.get('/notes/{note_id}')
async def get_note(note_id: str):
    with Session(engine) as session:
        n = session.get(Note, note_id)
        if not n:
            raise HTTPException(status_code=404, detail='note not found')
        return n

@app.post('/search')
async def search(req: SearchRequest):
    q_emb = compute_embedding(req.query)
    results = faiss_mgr.query(q_emb, top_k=req.top_k)
    note_ids = [r[0] for r in results]
    with Session(engine) as session:
        notes = session.exec(select(Note).where(Note.id.in_(note_ids))).all()
        merged = session.exec(select(MergedSummary)).all()
        best_merge = None
        best_overlap = 0
        for m in merged:
            srcs = set(m.source_note_ids.split(',')) if m.source_note_ids else set()
            overlap = len(srcs.intersection(set(note_ids)))
            if overlap > best_overlap:
                best_overlap = overlap
                best_merge = m
        if best_merge:
            return {"summary": best_merge.content, "source_note_ids": best_merge.source_note_ids.split(','), "merge_id": best_merge.id}
        merged_text = simple_summarize([n.content for n in notes], max_sentences=6)
        return {"summary": merged_text, "source_note_ids": note_ids}

@app.post('/admin/trigger-merge')
async def trigger_merge():
    with Session(engine) as session:
        job = MergeJob()
        session.add(job)
        session.commit()
        session.refresh(job)
    return {"job_id": job.id}

@app.on_event("shutdown")
async def shutdown_event():
    global STOP_WORKER
    STOP_WORKER = True
    worker_thread.join(timeout=2)