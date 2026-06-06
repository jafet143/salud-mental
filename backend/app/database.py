# app/database.py
import os
from dotenv import load_dotenv, find_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Carga .env aunque ejecutes uvicorn desde otra carpeta
load_dotenv(find_dotenv())

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise RuntimeError(
        "DATABASE_URL no está definido. Verifica tu .env y desde dónde ejecutas uvicorn."
    )

# pool_pre_ping evita 'server closed the connection unexpectedly'
engine = create_engine(DB_URL, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

