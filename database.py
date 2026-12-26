from dotenv import load_dotenv
import os
from sqlalchemy import (
    create_engine,
)
from sqlalchemy.orm import (
    sessionmaker,
    DeclarativeBase,
)

load_dotenv()

raw_url = os.getenv("DATABASE_URL")
if not raw_url:
    raise RuntimeError("DATABASE_URL is missing from .env")

DATABASE_URL: str = raw_url

engine = create_engine(DATABASE_URL)
session_local = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = session_local()
    try:
        yield db
    finally:
        db.close()
