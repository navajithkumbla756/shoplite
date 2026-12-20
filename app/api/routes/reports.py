from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.order import SalesReportRead
from app.services.order_service import OrderService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/sales", response_model=SalesReportRead)
def sales_report(
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return OrderService(db).sales_report(date_from, date_to)