from decimal import Decimal
from sqlalchemy.orm import Session
from app.core.exceptions import NotFoundError
from app.models.product import Category, Product
from app.repositories.product_repo import ProductRepository
from app.schemas.product import CategoryCreate, ProductCreate, ProductUpdate


class ProductService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ProductRepository(db)

    def list_categories(self) -> list[Category]:
        return self.repo.list_categories()

    def create_category(self, payload: CategoryCreate) -> Category:
        cat = self.repo.create_category(payload.name)
        self.db.commit()
        self.db.refresh(cat)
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
        is_admin: bool = False,
    ) -> list[Product]:
        return self.repo.list_products(
            skip=skip,
            limit=limit,
            category_id=category_id,
            min_price=min_price,
            max_price=max_price,
            search=search,
            in_stock=in_stock,
            sort_by=sort_by,
            sort_dir=sort_dir,
            include_inactive=is_admin,
        )

    def get_active_product(self, product_id: int, is_admin: bool = False) -> Product:
        product = self.repo.get_by_id(product_id)
        if not product or (not is_admin and not product.is_active):
            raise NotFoundError("Product not found.")
        return product

    def create_product(self, payload: ProductCreate) -> Product:
        if not self.repo.get_category(payload.category_id):
            raise NotFoundError("Category not found.")
        product = Product(**payload.model_dump())
        self.repo.create(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def update_product(self, product_id: int, payload: ProductUpdate) -> Product:
        product = self.repo.get_by_id(product_id)
        if not product:
            raise NotFoundError("Product not found.")
        updates = payload.model_dump(exclude_unset=True)
        if "category_id" in updates and not self.repo.get_category(updates["category_id"]):
            raise NotFoundError("Category not found.")
        for key, value in updates.items():
            setattr(product, key, value)
        self.db.commit()
        self.db.refresh(product)
        return product

    def soft_delete_product(self, product_id: int) -> None:
        product = self.repo.get_by_id(product_id)
        if not product:
            raise NotFoundError("Product not found.")
        product.is_active = False
        self.db.commit()

    def restock_product(self, product_id: int, quantity: int) -> Product:
        product = self.repo.get_by_id(product_id)
        if not product:
            raise NotFoundError("Product not found.")
        product.stock += quantity
        self.db.commit()
        self.db.refresh(product)
        return product