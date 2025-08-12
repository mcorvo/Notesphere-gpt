from sqlmodel import SQLModel, create_engine
import os

DB_FILE = "notes.db"
engine = create_engine(f"sqlite:///{DB_FILE}", echo=False, connect_args={"check_same_thread": False})

def init_db():
    SQLModel.metadata.create_all(engine)