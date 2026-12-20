from decimal import Decimal
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session
from app.models.product import Category, Product


class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_categories(self) -> list[Category]:
        return list(self.db.scalars(select(Category).order_by(Category.name)).all())

    def get_category(self, category_id: int) -> Category | None:
        return self.db.get(Category, category_id)

    def create_category(self, name: str) -> Category:
        cat = Category(name=name)
        self.db.add(cat)
        self.db.flush()
        return cat

    def list_products(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        category_id: int | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        search: str | None = None,
        in_stock: bool | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        include_inactive: bool = False,
    ) -> list[Product]:
        stmt = select(Product)
        if not include_inactive:
            stmt = stmt.where(Product.is_active.is_(True))
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
        if search:
            stmt = stmt.where(Product.name.ilike(f"%{search}%"))
        if in_stock is True:
            stmt = stmt.where(Product.stock > 0)
        elif in_stock is False:
            stmt = stmt.where(Product.stock == 0)

        col = Product.price if sort_by == "price" else Product.created_at
        stmt = stmt.order_by(asc(col) if sort_dir == "asc" else desc(col))
        stmt = stmt.offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)

    def get_many_for_update(self, product_ids: list[int]) -> list[Product]:
        # Sorted order prevents deadlocks during concurrent checkouts
        stmt = (
            select(Product)
            .where(Product.id.in_(sorted(product_ids)))
            .order_by(Product.id)
            .with_for_update()
        )
        return list(self.db.scalars(stmt).all())

    def create(self, product: Product) -> Product:
        self.db.add(product)
        self.db.flush()
        return product