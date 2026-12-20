from sqlalchemy.orm import Session
from app.core.exceptions import NotFoundError
from app.models.coupon import Coupon
from app.repositories.coupon_repo import CouponRepository
from app.schemas.coupon import CouponCreate, CouponUpdate


class CouponService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CouponRepository(db)

    def list_coupons(self) -> list[Coupon]:
        return self.repo.list_all()

    def create_coupon(self, payload: CouponCreate) -> Coupon:
        coupon = Coupon(**payload.model_dump())
        self.repo.create(coupon)
        self.db.commit()
        self.db.refresh(coupon)
        return coupon

    def update_coupon(self, coupon_id: int, payload: CouponUpdate) -> Coupon:
        coupon = self.repo.get_by_id(coupon_id)
        if not coupon:
            raise NotFoundError("Coupon not found.")
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(coupon, key, value)
        self.db.commit()
        self.db.refresh(coupon)
        return coupon