from fastapi import FastAPI, HTTPException, status, Depends
from sqlalchemy import (
    create_engine,
)
from sqlalchemy.orm import Session, sessionmaker, DeclarativeBase
from sqlalchemy.exc import IntegrityError
from schemas import MenuItemCreate, MenuItemRead
from models import MenuItem
from database import get_db

app = FastAPI()

DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
session_local = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


@app.post("/menu", status_code=status.HTTP_201_CREATED, response_model=MenuItemRead)
def create_menu_item(item: MenuItemCreate, db: Session = Depends(get_db)):
    menu_item = MenuItem(**item.model_dump())
    db.add(menu_item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Menu item already exists"
        )
    db.refresh(menu_item)
    return menu_item
