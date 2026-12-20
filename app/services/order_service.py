from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models.order import Order, OrderItem, OrderStatus
from app.models.user import User, UserRole
from app.repositories.coupon_repo import CouponRepository
from app.repositories.order_repo import OrderRepository
from app.repositories.product_repo import ProductRepository
from app.schemas.order import OrderCreate


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# Rule 6: Order status machine
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.product_repo = ProductRepository(db)
        self.coupon_repo = CouponRepository(db)

    def create_order(self, user: User, payload: OrderCreate) -> Order:
        try:
            product_ids = [item.product_id for item in payload.items]
            # Rule 3: Lock product rows with SELECT ... FOR UPDATE
            products = self.product_repo.get_many_for_update(product_ids)
            product_map = {p.id: p for p in products}

            if len(product_map) != len(product_ids):
                raise NotFoundError("One or more products do not exist.")

            subtotal = Decimal("0.00")
            order_items: list[OrderItem] = []

            for item in payload.items:
                product = product_map[item.product_id]
                # Rule 11: Inactive products cannot be ordered
                if not product.is_active:
                    raise BadRequestError(f"Product '{product.name}' is unavailable.")
                # Rule 1: Stock check across every item
                if product.stock < item.quantity:
                    raise ConflictError(f"Insufficient stock for '{product.name}'. Available: {product.stock}.")

                # Rule 2 & 5: Atomic stock deduction + price snapshot
                product.stock -= item.quantity
                unit_price = money(product.price)
                line_total = money(unit_price * item.quantity)
                subtotal = money(subtotal + line_total)

                order_items.append(
                    OrderItem(
                        product_id=product.id,
                        quantity=item.quantity,
                        unit_price=unit_price,
                        line_total=line_total,
                    )
                )

            # Rule 10: Bulk discount (> 5000 gets 5%)
            bulk_discount = money(subtotal * Decimal("0.05")) if subtotal > Decimal("5000.00") else Decimal("0.00")
            coupon_discount = Decimal("0.00")
            coupon = None

            # Rule 9: Coupon validation & usage tracking
            if payload.coupon_code:
                coupon = self.coupon_repo.get_by_code_for_update(payload.coupon_code)
                if not coupon or not coupon.is_active:
                    raise BadRequestError("Invalid or inactive coupon code.")
                if coupon.expires_at and coupon.expires_at <= datetime.now(timezone.utc):
                    raise BadRequestError("Coupon has expired.")
                if coupon.times_used >= coupon.max_uses:
                    raise BadRequestError("Coupon usage limit reached.")

                coupon_discount = money(subtotal * (Decimal(coupon.percent_off) / Decimal("100")))
                coupon.times_used += 1

            # Rule 10: Only the larger discount is used
            discount_amount = max(bulk_discount, coupon_discount)
            total = money(subtotal - discount_amount)

            order = Order(
                user_id=user.id,
                status=OrderStatus.PENDING,
                subtotal=subtotal,
                discount_amount=discount_amount,
                total=total,
                coupon_id=coupon.id if coupon else None,
                items=order_items,
            )
            self.order_repo.create(order)
            self.db.commit()
            self.db.refresh(order)
            return order
        except Exception:
            self.db.rollback()
            raise

    def list_orders(
        self,
        user: User,
        status: OrderStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Order]:
        # Rule 8: Customers see own orders; admins see all
        target_user_id = None if user.role == UserRole.ADMIN else user.id
        return self.order_repo.list_orders(user_id=target_user_id, status=status, skip=skip, limit=limit)

    def get_order(self, user: User, order_id: int) -> Order:
        order = self.order_repo.get_by_id(order_id)
        # Rule 8 & Endpoint table: 404 if missing or belongs to someone else
        if not order or (user.role != UserRole.ADMIN and order.user_id != user.id):
            raise NotFoundError("Order not found.")
        return order

    def pay_order(self, user: User, order_id: int) -> Order:
        try:
            order = self.order_repo.get_by_id(order_id, with_lock=True)
            if not order or order.user_id != user.id:
                raise NotFoundError("Order not found.")
            if OrderStatus.PAID not in ALLOWED_TRANSITIONS[order.status]:
                raise ConflictError(f"Cannot transition order from '{order.status.value}' to 'paid'.")
            order.status = OrderStatus.PAID
            self.db.commit()
            self.db.refresh(order)
            return order
        except Exception:
            self.db.rollback()
            raise

    def cancel_order(self, user: User, order_id: int) -> Order:
        try:
            order = self.order_repo.get_by_id(order_id, with_lock=True)
            if not order or (user.role != UserRole.ADMIN and order.user_id != user.id):
                raise NotFoundError("Order not found.")

            # Rule 6 & 8: Customers can only cancel pending; paid -> cancelled is admin only
            if order.status == OrderStatus.PAID and user.role != UserRole.ADMIN:
                raise ForbiddenError("Only admins can cancel a paid order.")
            if OrderStatus.CANCELLED not in ALLOWED_TRANSITIONS[order.status]:
                raise ConflictError(f"Cannot transition order from '{order.status.value}' to 'cancelled'.")

            # Rule 7: Restore stock for every item (do NOT restore coupon times_used per Rule 9)
            product_ids = [item.product_id for item in order.items]
            products = self.product_repo.get_many_for_update(product_ids)
            product_map = {p.id: p for p in products}
            for item in order.items:
                product_map[item.product_id].stock += item.quantity

            order.status = OrderStatus.CANCELLED
            self.db.commit()
            self.db.refresh(order)
            return order
        except Exception:
            self.db.rollback()
            raise

    def update_status(self, order_id: int, new_status: OrderStatus) -> Order:
        try:
            order = self.order_repo.get_by_id(order_id, with_lock=True)
            if not order:
                raise NotFoundError("Order not found.")
            if new_status not in {OrderStatus.SHIPPED, OrderStatus.DELIVERED}:
                raise BadRequestError("Status endpoint only accepts 'shipped' or 'delivered'.")
            if new_status not in ALLOWED_TRANSITIONS[order.status]:
                raise ConflictError(
                    f"Cannot transition order from '{order.status.value}' to '{new_status.value}'."
                )
            order.status = new_status
            self.db.commit()
            self.db.refresh(order)
            return order
        except Exception:
            self.db.rollback()
            raise

    def sales_report(self, date_from: datetime | None, date_to: datetime | None) -> dict:
        return self.order_repo.get_sales_report(date_from, date_to)