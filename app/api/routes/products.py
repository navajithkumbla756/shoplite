from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.api.deps import get_optional_user, require_admin
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.product import (
    CategoryCreate,
    CategoryRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    RestockRequest,
)
from app.services.product_service import ProductService

router = APIRouter(tags=["Categories & Products"])


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    return ProductService(db).list_categories()


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return ProductService(db).create_category(payload)


@router.get("/products", response_model=list[ProductRead])
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category_id: int | None = None,
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    search: str | None = None,
    in_stock: bool | None = None,
    sort_by: Literal["price", "created_at"] = "created_at",
    sort_dir: Literal["asc", "desc"] = "desc",
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    is_admin = bool(current_user and current_user.role == UserRole.ADMIN)
    return ProductService(db).list_products(
        skip=skip,
        limit=limit,
        category_id=category_id,
        min_price=min_price,
        max_price=max_price,
        search=search,
        in_stock=in_stock,
        sort_by=sort_by,
        sort_dir=sort_dir,
        is_admin=is_admin,
    )


@router.get("/products/{product_id}", response_model=ProductRead)
def get_product(
    product_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    is_admin = bool(current_user and current_user.role == UserRole.ADMIN)
    return ProductService(db).get_active_product(product_id, is_admin=is_admin)


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return ProductService(db).create_product(payload)


@router.patch("/products/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return ProductService(db).update_product(product_id, payload)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    ProductService(db).soft_delete_product(product_id)


@router.post("/products/{product_id}/restock", response_model=ProductRead)
def restock_product(
    product_id: int,
    payload: RestockRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return ProductService(db).restock_product(product_id, payload.quantity)