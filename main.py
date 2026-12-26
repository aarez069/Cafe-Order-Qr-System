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
    declarative_base,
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
Base = declarative_base()


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone_no: Mapped[str] = mapped_column(String(15), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    orders: Mapped[list["Orders"]] = relationship("Orders", back_populates="customers")


class MenuItem(Base):
    __tablename__ = "menu_items"
    __table_args__ = (CheckConstraint("paisa > 0", name="check_paisa_is_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    paisa: Mapped[int] = mapped_column(nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Order_status(str, enum.Enum):
    PENDING_PAYMENT = "PENDING_PAYMENT"
    PAID = "PAID"
    PREPARING = "PREPARING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class Orders(Base):
    __tablename__ = "orders"
    __table_args__ = (
        ForeignKeyConstraint(
            columns=["customer_id"],
            refcolumns=["customers.id"],
            name="fk_orders_customer_id",
            ondelete="RESTRICT",
        ),
        CheckConstraint("total_paisa > 0", name="total_paisa_is_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(nullable=False, index=True)
    table_id: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[Order_status] = mapped_column(
        Enum(Order_status, name="order_status", native_enum=True),
        nullable=False,
        default=Order_status.PENDING_PAYMENT,
    )
    total_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    customers: Mapped["Customer"] = relationship("Customer", back_populates="orders")
    orderitems: Mapped[list["OrderItems"]] = relationship(
        "OrderItems", back_populates="orders"
    )
    orderevents: Mapped[list["OrderEvents"]] = relationship(
        "OrderEvents", back_populates="orders"
    )


class OrderItems(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["order_id"], ["orders.id"], name="fk_order_id_ordersid", ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["menu_item_id"],
            ["menu_items.id"],
            name="fk_menu_item_id_menu_itemsid",
            ondelete="RESTRICT",
        ),
        CheckConstraint("quantity>0", name="ck_quantity_is_positive"),
        CheckConstraint("unit_price_paisa>0", name="ck_unit_price_paisa_is_positive"),
        CheckConstraint(
            "line_total_paisa > 0", name="ck_order_items_line_total_positive"
        ),
        UniqueConstraint(
            "order_id", "menu_item_id", name="uq_order_items_order_menu_item"
        ),
        CheckConstraint(
            "line_total_paisa = quantity*unit_price_paisa",
            name="ck_unit_price_paisa_and_line_total_paisa_relation",
        ),
    )
    orders: Mapped["Orders"] = relationship("Orders", back_populates="orderitems")

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(nullable=False, index=True)
    menu_item_id: Mapped[int] = mapped_column(nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total_paisa: Mapped[int] = mapped_column(Integer, nullable=False)


class OrderEvents(Base):
    __tablename__ = "order_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_orderevents_id_ordersid",
            ondelete="CASCADE",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(index=True, nullable=False)
    from_status: Mapped[Order_status | None] = mapped_column(
        Enum(Order_status, name="order_status", native_enum=True),
    )
    to_status: Mapped[Order_status] = mapped_column(
        Enum(Order_status, name="order_status", native_enum=True), nullable=False
    )
    actor_type: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    orders: Mapped["Orders"] = relationship("Orders", back_populates="orderevents")
