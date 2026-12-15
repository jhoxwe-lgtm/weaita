from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from decimal import Decimal
import uuid

from app.models.product import Product, Category, ProductImage, StockMovement, StockMovementType
from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    CategoryCreate,
    CategoryUpdate,
    StockMovementCreate,
    StockAdjustmentRequest,
    BulkStockUpdate,
)


class ProductService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # Categories
    async def create_category(self, data: CategoryCreate) -> Category:
        category = Category(**data.model_dump())
        self.db.add(category)
        await self.db.commit()
        await self.db.refresh(category)
        return category

    async def get_category(self, category_id: uuid.UUID) -> Category | None:
        result = await self.db.execute(
            select(Category).options(selectinload(Category.children)).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()

    async def update_category(self, category_id: uuid.UUID, data: CategoryUpdate) -> Category | None:
        result = await self.db.execute(select(Category).where(Category.id == category_id))
        category = result.scalar_one_or_none()
        if not category:
            return None

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(category, field, value)

        await self.db.commit()
        await self.db.refresh(category)
        return category

    async def delete_category(self, category_id: uuid.UUID) -> bool:
        result = await self.db.execute(select(Category).where(Category.id == category_id))
        category = result.scalar_one_or_none()
        if not category:
            return False

        # Check if has products
        result = await self.db.execute(select(func.count(Product.id)).where(Product.category_id == category_id))
        if result.scalar() > 0:
            raise ValueError("No se puede eliminar una categoría con productos asignados")

        await self.db.delete(category)
        await self.db.commit()
        return True

    # Products
    async def create_product(self, data: ProductCreate) -> Product:
        # Check SKU unique
        result = await self.db.execute(select(Product).where(Product.sku == data.sku))
        if result.scalar_one_or_none():
            raise ValueError("El SKU ya existe")

        # Check barcode unique if provided
        if data.barcode:
            result = await self.db.execute(select(Product).where(Product.barcode == data.barcode))
            if result.scalar_one_or_none():
                raise ValueError("El código de barras ya existe")

        images_data = data.images
        product_data = data.model_dump(exclude={"images"})

        product = Product(**product_data)
        self.db.add(product)
        await self.db.flush()

        # Add images
        for img_data in images_data:
            image = ProductImage(product_id=product.id, **img_data.model_dump())
            self.db.add(image)

        await self.db.commit()
        await self.db.refresh(product, attribute_names=["category", "images"])
        return product

    async def get_product(self, product_id: uuid.UUID) -> Product | None:
        result = await self.db.execute(
            select(Product).options(
                selectinload(Product.category),
                selectinload(Product.images),
            ).where(Product.id == product_id)
        )
        return result.scalar_one_or_none()

    async def get_product_by_barcode(self, barcode: str) -> Product | None:
        result = await self.db.execute(
            select(Product).options(
                selectinload(Product.category),
                selectinload(Product.images),
            ).where(Product.barcode == barcode, Product.is_active == True)
        )
        return result.scalar_one_or_none()

    async def search_products(self, query: str, limit: int = 10) -> List[Product]:
        result = await self.db.execute(
            select(Product).options(
                selectinload(Product.category),
                selectinload(Product.images),
            ).where(
                Product.is_active == True,
                or_(
                    Product.name.ilike(f"%{query}%"),
                    Product.sku.ilike(f"%{query}%"),
                    Product.barcode.ilike(f"%{query}%"),
                ),
            ).limit(limit)
        )
        return list(result.scalars().all())

    async def update_product(self, product_id: uuid.UUID, data: ProductUpdate) -> Product | None:
        result = await self.db.execute(select(Product).where(Product.id == product_id))
        product = result.scalar_one_or_none()
        if not product:
            return None

        # Check SKU unique if changing
        if data.sku and data.sku != product.sku:
            result = await self.db.execute(select(Product).where(Product.sku == data.sku, Product.id != product_id))
            if result.scalar_one_or_none():
                raise ValueError("El SKU ya existe")

        # Check barcode unique if changing
        if data.barcode and data.barcode != product.barcode:
            result = await self.db.execute(select(Product).where(Product.barcode == data.barcode, Product.id != product_id))
            if result.scalar_one_or_none():
                raise ValueError("El código de barras ya existe")

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(product, field, value)

        await self.db.commit()
        await self.db.refresh(product, attribute_names=["category", "images"])
        return product

    async def delete_product(self, product_id: uuid.UUID) -> bool:
        result = await self.db.execute(select(Product).where(Product.id == product_id))
        product = result.scalar_one_or_none()
        if not product:
            return False

        # Check if has sales
        from app.models.sale import SaleItem
        result = await self.db.execute(select(func.count(SaleItem.id)).where(SaleItem.product_id == product_id))
        if result.scalar() > 0:
            # Soft delete
            product.is_active = False
            await self.db.commit()
            return True

        await self.db.delete(product)
        await self.db.commit()
        return True

    # Stock Movements
    async def create_stock_movement(
        self,
        product_id: uuid.UUID,
        type: StockMovementType,
        quantity: int,
        reference_type: str | None = None,
        reference_id: uuid.UUID | None = None,
        user_id: uuid.UUID | None = None,
        notes: str | None = None,
    ) -> StockMovement:
        result = await self.db.execute(select(Product).where(Product.id == product_id))
        product = result.scalar_one_or_none()

        if not product:
            raise ValueError("Producto no encontrado")

        if not product.track_stock:
            raise ValueError("Este producto no tiene control de stock")

        previous_stock = product.stock_quantity

        if type in (StockMovementType.OUT, StockMovementType.RETURN):
            new_stock = previous_stock - quantity
            if new_stock < 0:
                raise ValueError(f"Stock insuficiente. Disponible: {previous_stock}")
        else:
            new_stock = previous_stock + quantity

        product.stock_quantity = new_stock

        movement = StockMovement(
            product_id=product_id,
            type=type,
            quantity=quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            user_id=user_id,
            notes=notes,
            previous_stock=previous_stock,
            new_stock=new_stock,
        )
        self.db.add(movement)
        await self.db.commit()
        await self.db.refresh(movement)
        return movement

    async def adjust_stock(self, data: StockAdjustmentRequest, user_id: uuid.UUID) -> StockMovement:
        result = await self.db.execute(select(Product).where(Product.id == data.product_id))
        product = result.scalar_one_or_none()

        if not product:
            raise ValueError("Producto no encontrado")

        if not product.track_stock:
            raise ValueError("Este producto no tiene control de stock")

        previous_stock = product.stock_quantity
        difference = data.new_quantity - previous_stock

        if difference == 0:
            raise ValueError("El stock ya tiene ese valor")

        movement_type = StockMovementType.IN if difference > 0 else StockMovementType.OUT
        product.stock_quantity = data.new_quantity

        movement = StockMovement(
            product_id=product.id,
            type=StockMovementType.ADJUSTMENT,
            quantity=abs(difference),
            reference_type="adjustment",
            user_id=user_id,
            notes=data.reason,
            previous_stock=previous_stock,
            new_stock=data.new_quantity,
        )
        self.db.add(movement)
        await self.db.commit()
        await self.db.refresh(movement)
        return movement

    async def bulk_adjust_stock(self, data: BulkStockUpdate, user_id: uuid.UUID) -> dict:
        success = 0
        errors = []

        for update in data.updates:
            result = await self.db.execute(select(Product).where(Product.id == update.product_id))
            product = result.scalar_one_or_none()

            if not product:
                errors.append(f"Producto {update.product_id}: no encontrado")
                continue

            if not product.track_stock:
                errors.append(f"Producto {product.sku}: no tiene control de stock")
                continue

            previous_stock = product.stock_quantity
            difference = update.new_quantity - previous_stock

            if difference == 0:
                continue

            movement_type = StockMovementType.IN if difference > 0 else StockMovementType.OUT
            product.stock_quantity = update.new_quantity

            movement = StockMovement(
                product_id=product.id,
                type=StockMovementType.ADJUSTMENT,
                quantity=abs(difference),
                reference_type="bulk_adjustment",
                user_id=user_id,
                notes=update.reason,
                previous_stock=previous_stock,
                new_stock=update.new_quantity,
            )
            self.db.add(movement)
            success += 1

        await self.db.commit()

        return {"success": success, "errors": errors}