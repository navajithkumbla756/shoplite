from datetime import datetime
from decimal import Decimal
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, selectinload
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product


class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, order_id: int, with_lock: bool = False) -> Order | None:
        stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
        if with_lock:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def list_orders(
        self,
        *,
        user_id: int | None = None,
        status: OrderStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Order]:
        stmt = select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc())
        if user_id is not None:
            stmt = stmt.where(Order.user_id == user_id)
        if status is not None:
            stmt = stmt.where(Order.status == status)
        return list(self.db.scalars(stmt.offset(skip).limit(limit)).all())

    def create(self, order: Order) -> Order:
        self.db.add(order)
        self.db.flush()
        return order

    def get_sales_report(self, date_from: datetime | None, date_to: datetime | None) -> dict:
        base_filter = [Order.status != OrderStatus.CANCELLED]
        if date_from is not None:
            base_filter.append(Order.created_at >= date_from)
        if date_to is not None:
            base_filter.append(Order.created_at <= date_to)

        totals_stmt = select(
            func.coalesce(func.sum(Order.total), Decimal("0.00")),
            func.count(Order.id),
        ).where(*base_filter)
        total_revenue, order_count = self.db.execute(totals_stmt).one()

        top_stmt = (
            select(
                Product.id.label("product_id"),
                Product.name.label("name"),
                Product.sku.label("sku"),
                func.sum(OrderItem.quantity).label("total_quantity_sold"),
                func.sum(OrderItem.line_total).label("total_revenue"),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(*base_filter)
            .group_by(Product.id, Product.name, Product.sku)
            .order_by(desc("total_quantity_sold"))
            .limit(5)
        )
        top_rows = self.db.execute(top_stmt).mappings().all()

        return {
            "total_revenue": Decimal(total_revenue).quantize(Decimal("0.01")),
            "order_count": int(order_count),
            "top_products": [dict(r) for r in top_rows],
        }