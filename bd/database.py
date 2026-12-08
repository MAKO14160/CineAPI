
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

base_dir = Path(__file__).resolve().parent

databaseUrl = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(base_dir / 'movies.sqlite').as_posix()}"
)

# Compatibilidad con PostgreSQL
if databaseUrl.startswith("postgres://"):
    databaseUrl = databaseUrl.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
elif databaseUrl.startswith("postgresql://"):
    databaseUrl = databaseUrl.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

if databaseUrl.startswith("sqlite"):
    engine = create_engine(
        databaseUrl,
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(
        databaseUrl,
        pool_pre_ping=True
    )

Session = sessionmaker(bind=engine)

Base = declarative_base()
