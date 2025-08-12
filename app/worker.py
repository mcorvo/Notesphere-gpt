import threading, time
from sqlmodel import Session, select
from .database import engine
from .models import MergeJob
from .merge import perform_merge_job

STOP_WORKER = False

def merge_worker_loop(poll_interval=5):
    while not STOP_WORKER:
        with Session(engine) as session:
            jobs = session.exec(select(MergeJob).where(MergeJob.status == 'pending')).all()
            for job in jobs:
                job.status = 'running'
                session.add(job)
                session.commit()
                try:
                    perform_merge_job(job.id)
                    job.status = 'done'
                except:
                    job.status = 'failed'
                session.add(job)
                session.commit()
        time.sleep(poll_interval)

worker_thread = threading.Thread(target=merge_worker_loop, daemon=True)