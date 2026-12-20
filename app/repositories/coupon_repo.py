from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.coupon import Coupon


class CouponRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[Coupon]:
        return list(self.db.scalars(select(Coupon).order_by(Coupon.id.desc())).all())

    def get_by_id(self, coupon_id: int) -> Coupon | None:
        return self.db.get(Coupon, coupon_id)

    def get_by_code_for_update(self, code: str) -> Coupon | None:
        stmt = (
            select(Coupon)
            .where(func.lower(Coupon.code) == code.strip().lower())
            .with_for_update()
        )
        return self.db.scalar(stmt)

    def create(self, coupon: Coupon) -> Coupon:
        self.db.add(coupon)
        self.db.flush()
        return coupon