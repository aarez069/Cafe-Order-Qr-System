from fastapi import FastAPI
from sqlalchemy import (
    create_engine,
    func,
    String,
    DateTime,
    Boolean,
    CheckConstraint,
    ForeignKeyConstraint,
    Integer,
    Enum,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    session,
    sessionmaker,
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)
from datetime import datetime
import enum

app = FastAPI()

DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
session_local = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass
