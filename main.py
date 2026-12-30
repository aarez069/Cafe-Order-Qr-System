from fastapi import FastAPI, HTTPException, status, Depends, Query, Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker, DeclarativeBase
from sqlalchemy.exc import IntegrityError
from schemas import MenuItemCreate, MenuItemRead, MenuItemUpdate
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


@app.get("/menu", status_code=status.HTTP_200_OK, response_model=list[MenuItemRead])
def get_menu_item(
    db: Session = Depends(get_db),
    name: str | None = Query(
        default=None,
        description="Enter the name across which you want to filter",
        min_length=1,
    ),
    category: str | None = Query(
        default=None, description="Enter the specific category you want to see"
    ),
    is_available: bool | None = Query(
        default=True,
        description="Enter True or False based on the availaibity you want",
    ),
    is_active: bool | None = Query(
        default=True, description="Enter True or False based on the continuity you want"
    ),
):
    str_search = {"name": name, "category": category}
    bool_search = {"is_available": is_available, "is_active": is_active}
    str_search_by = {}
    for i in str_search.values():
        if i is not None:
            key_str = next((k for k, v in str_search.items() if v == i))
            str_search_by[key_str] = i
    smt = select(MenuItem)

    for key, value in str_search_by.items():
        smt = smt.where(getattr(MenuItem, key) == value)
    for key, value in bool_search.items():
        if value is not None:
            smt = smt.where(getattr(MenuItem, key) == value)

    return db.scalars(smt.order_by(MenuItem.id)).all()


@app.get("/menu/{item_id}", response_model=MenuItemRead, status_code=status.HTTP_200_OK)
def get_menu_item_by_id(item_id: int = Path(gt=0), db: Session = Depends(get_db)):
    item = db.get(MenuItem, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such item exists"
        )
    return item


@app.patch(
    "/menu/{menu_id}", status_code=status.HTTP_200_OK, response_model=MenuItemRead
)
def update_menu_item(
    updated_field: MenuItemUpdate, menu_id: int, db: Session = Depends(get_db)
):
    payload = updated_field.model_dump(exclude_unset=True)
    payload = {k: v for k, v in payload.items() if v is not None}
    menu_item = db.get(MenuItem, menu_id)
    if not menu_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such item exists"
        )
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select atleast one field to update",
        )
    for key, value in payload.items():
        setattr(menu_item, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate item already exists",
        )
    db.refresh(menu_item)
    return menu_item


@app.delete(
    "/menu/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(MenuItem, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such item found"
        )
    try:
        db.delete(item)
        db.commit()
        return None
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Item is currently in an order"
        )
