from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=10)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1, max_length=20)
    coupon_code: str | None = None

    @field_validator("items")
    @classmethod
    def no_duplicate_products(cls, items: list[OrderItemCreate]) -> list[OrderItemCreate]:
        product_ids = [item.product_id for item in items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Duplicate product_id values are not allowed in a single order.")
        return items


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: OrderStatus
    subtotal: Decimal
    discount_amount: Decimal
    total: Decimal
    coupon_id: int | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]


class TopProductRead(BaseModel):
    product_id: int
    name: str
    sku: str
    total_quantity_sold: int
    total_revenue: Decimal


class SalesReportRead(BaseModel):
    total_revenue: Decimal
    order_count: int
    top_products: list[TopProductRead]