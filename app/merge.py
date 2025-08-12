from sklearn.cluster import DBSCAN
from .database import engine
from sqlmodel import Session, select
from .models import Note, MergedSummary
from .summarizer import simple_summarize
from .embeddings import faiss_mgr

def cluster_notes_by_embeddings(eps=0.5, min_samples=2):
    if faiss_mgr.embeddings is None or len(faiss_mgr.ids) == 0:
        return []
    X = faiss_mgr.embeddings.copy()
    clustering = DBSCAN(metric='cosine', eps=eps, min_samples=min_samples).fit(X)
    clusters = {}
    for idx, lbl in enumerate(clustering.labels_):
        if lbl == -1:
            continue
        clusters.setdefault(str(lbl), []).append(faiss_mgr.ids[idx])
    return list(clusters.values())

def perform_merge_job(job_id: str):
    with Session(engine) as session:
        clusters = cluster_notes_by_embeddings()
        for cluster in clusters:
            notes = session.exec(select(Note).where(Note.id.in_(cluster))).all()
            merged = simple_summarize([n.content for n in notes], max_sentences=6)
            topic_key = "topic_" + str(abs(hash(tuple(sorted(cluster)))))[:10]
            ms = MergedSummary(topic_key=topic_key, content=merged, source_note_ids=','.join([n.id for n in notes]), model_version='prototype-0')
            session.add(ms)
        session.commit()
        faiss_mgr.persist()