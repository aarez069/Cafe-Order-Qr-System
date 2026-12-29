from pydantic import BaseModel, Field, ConfigDict
from typing import Annotated
from datetime import datetime
from models import Order_status


class CustomerCreate(BaseModel):
    name: Annotated[str, Field(max_length=120, min_length=1)]
    phone_no: Annotated[str, Field(max_length=15, min_length=1)]


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Annotated[int, Field(gt=0)]
    name: Annotated[str, Field(max_length=120, min_length=1)]
    phone_no: Annotated[str, Field(max_length=15, min_length=1)]
    created_at: datetime


class MenuItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Annotated[int, Field(gt=0)]
    name: Annotated[str, Field(max_length=120, min_length=1)]
    paisa: Annotated[int, Field(gt=0)]
    category: Annotated[str, Field(max_length=120, min_length=1)]
    is_available: bool
    is_active: bool


class MenuItemCreate(BaseModel):
    name: Annotated[str, Field(max_length=120, min_length=1)]
    paisa: Annotated[int, Field(gt=0)]
    category: Annotated[str, Field(max_length=120, min_length=1)]
    is_available: bool = True
    is_active: bool = True


class MenuItemUpdate(BaseModel):
    name: Annotated[str | None, Field(max_length=120, min_length=1)] = None
    paisa: Annotated[int | None, Field(gt=0)] = None
    category: Annotated[str | None, Field(max_length=120, min_length=1)] = None
    is_available: bool | None = None
    is_active: bool | None = None


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Annotated[int, Field(gt=0)]
    order_id: Annotated[int, Field(gt=0)]
    menu_item_id: Annotated[int, Field(gt=0)]
    quantity: Annotated[int, Field(gt=0)]
    unit_price_paisa: Annotated[int, Field(gt=0)]
    line_total_paisa: Annotated[int, Field(gt=0)]


class OrderItemCreate(BaseModel):
    order_id: Annotated[int, Field(gt=0)]
    menu_item_id: Annotated[int, Field(gt=0)]
    quantity: Annotated[int, Field(gt=0)]


class OrderItemInput(BaseModel):
    menu_item_id: Annotated[int, Field(gt=0)]
    quantity: Annotated[int, Field(gt=0)]


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Annotated[int, Field(gt=0)]
    customer_id: Annotated[int, Field(gt=0)]
    table_id: Annotated[int, Field(gt=0)]
    status: Order_status
    total_paisa: Annotated[int, Field(gt=0)]
    created_at: datetime
    orderitems: list[OrderItemRead] = []


class OrderCreate(BaseModel):
    table_id: Annotated[int, Field(gt=0)]
    orderitems: Annotated[list[OrderItemInput], Field(min_length=1)]
    customer_id: Annotated[int, Field(gt=0)]


class OrderUpdate(BaseModel):
    status: Order_status
