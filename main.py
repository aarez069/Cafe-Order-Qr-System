from fastapi import FastAPI, HTTPException, status, Depends, Query, Path
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session, sessionmaker, DeclarativeBase, selectinload
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from schemas import (
    MenuItemCreate,
    MenuItemRead,
    MenuItemUpdate,
    Order_status,
    OrderCreate,
    OrderItemInput,
    OrderItemRead,
    OrderRead,
    OrderUpdate,
)
from models import MenuItem, Orders, Customer, OrderItems, OrderEvents
from database import get_db

app = FastAPI()

DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
session_local = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


# Helper function
def resolve_customer(customer_id: int, db: Session) -> Customer:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No Customer Found"
        )
    return customer


# Endpoints for Menu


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


# Endpoints for Orders
# TODO(auth): remove customer_id from OrderCreate and enforce ownership in GET routes


@app.post("/order", status_code=status.HTTP_201_CREATED, response_model=OrderRead)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    customer = resolve_customer(payload.customer_id, db)
    items = payload.orderitems
    if not items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Order cannot be empty"
        )
    item_name = []
    menu_item = {}
    for item in items:
        if item.name.lower().strip() in item_name:
            pass
        else:
            item_name.append(item.name.strip().lower())
    menuitems = db.scalars(
        select(MenuItem)
        .where(func.lower(MenuItem.name).in_(item_name))
        .where(MenuItem.is_active.is_(True))
        .where(MenuItem.is_available.is_(True))
    ).all()
    if len(menuitems) != len(item_name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="One or More Items are invalid",
        )
    price = 0
    for item in items:
        for menuitem in menuitems:
            if item.name.lower().strip() == menuitem.name.lower().strip():
                price += menuitem.paisa * item.quantity
                if menuitem.id in menu_item:
                    menu_item[menuitem.id] = menu_item[menuitem.id] + item.quantity
                else:
                    menu_item[menuitem.id] = item.quantity

    order = Orders(
        customer_id=customer.id, table_id=payload.table_id, total_paisa=price
    )
    try:
        db.add(order)
        db.flush()
        order_items = []
        for item in menuitems:
            order_item = OrderItems(
                order_id=order.id,
                menu_item_id=item.id,
                name=item.name,
                quantity=menu_item[item.id],
                unit_price_paisa=item.paisa,
                line_total_paisa=menu_item[item.id] * item.paisa,
            )
            order_items.append(order_item)
        db.add_all(order_items)
        order_event = OrderEvents(
            order_id=order.id,
            from_status=None,
            to_status=Order_status.PENDING_PAYMENT,
            actor_type=f"Customer {customer.id}",
        )
        db.add(order_event)
        db.commit()
        return order
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paisa must be greater than zero",
        )
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating order",
        )


@app.get("/order", status_code=status.HTTP_200_OK, response_model=list[OrderRead])
def get_order(
    customer_id: int | None = Query(default=None),
    table_id: int | None = Query(default=None, gt=0),
    order_status: Order_status | None = Query(default=None),
    db: Session = Depends(get_db),
):
    try:
        stmt = select(Orders)
        if customer_id is not None:
            stmt = stmt.where(Orders.customer_id == customer_id)
        if table_id is not None:
            stmt = stmt.where(Orders.table_id == table_id)
        if order_status is not None:
            stmt = stmt.where(Orders.status == order_status)
        orders = db.scalars(stmt.options(selectinload(Orders.orderitems))).all()
        if not orders:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="No Orders Found!!!"
            )
        return orders
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database Error",
        )


@app.get("/order/{order_id}", status_code=status.HTTP_200_OK, response_model=OrderRead)
def get_order_by_order_id(order_id: int = Path(gt=0), db: Session = Depends(get_db)):
    try:
        order = db.scalars(
            select(Orders)
            .where(Orders.id == order_id)
            .options(selectinload(Orders.orderitems))
        ).first()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database Error"
        )
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No Order Found"
        )
    return order


@app.patch(
    "/order/{order_id}/status", status_code=status.HTTP_200_OK, response_model=OrderRead
)
def update_order_status(
    order_status: OrderUpdate,
    updater: str = Query(..., min_length=1),
    order_id: int = Path(gt=0),
    db: Session = Depends(get_db),
):
    try:
        order: Orders | None = db.scalar(
            select(Orders)
            .where(Orders.id == order_id)
            .options(selectinload(Orders.orderitems))
        )
        order_event: OrderEvents | None = db.scalar(
            select(OrderEvents)
            .where(OrderEvents.order_id == order_id)
            .order_by(OrderEvents.id.desc())
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error"
        )
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No Order Found"
        )
    if not order_event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="A Order must have atleast one order event in order to be Updated",
        )
    if order.status == order_status.status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Updated Order Status must be different from existing status",
        )
    try:
        new_order_event = OrderEvents(
            order_id=order.id,
            from_status=order.status,
            to_status=order_status.status,
            actor_type=updater,
        )
        order.status = order_status.status
        db.add(new_order_event)
        db.commit()
        db.refresh(order)
        return order
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database Error : {exc.__class__.__name__}",
        )
