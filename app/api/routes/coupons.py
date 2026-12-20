from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.coupon import CouponCreate, CouponRead, CouponUpdate
from app.services.coupon_service import CouponService

router = APIRouter(prefix="/coupons", tags=["Coupons"])


@router.post("", response_model=CouponRead, status_code=status.HTTP_201_CREATED)
def create_coupon(
    payload: CouponCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return CouponService(db).create_coupon(payload)


@router.get("", response_model=list[CouponRead])
def list_coupons(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return CouponService(db).list_coupons()


@router.patch("/{coupon_id}", response_model=CouponRead)
def update_coupon(
    coupon_id: int,
    payload: CouponUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return CouponService(db).update_coupon(coupon_id, payload)