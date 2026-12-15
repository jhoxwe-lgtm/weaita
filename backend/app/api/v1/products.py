from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from decimal import Decimal

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission, get_pagination, PaginationParams
from app.models.product import Product, Category, ProductImage, StockMovement, StockMovementType
from app.models.user import User
from app.models.sale import SaleItem
from app.schemas.product import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListParams,
    StockMovementCreate,
    StockMovementResponse,
    StockMovementListParams,
    StockAdjustmentRequest,
    BulkStockUpdate,
)
from app.schemas.common import PaginatedResponse, Message

router = APIRouter()


# Categories
@router.get("/categories", response_model=List[CategoryResponse])
async def list_categories(
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_permission("categories:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Category).options(selectinload(Category.children)).order_by(Category.sort_order, Category.name)
    if is_active is not None:
        query = query.where(Category.is_active == is_active)
    result = await db.execute(query)
    categories = result.scalars().all()
    return [CategoryResponse.model_validate(c) for c in categories]


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    current_user: User = Depends(require_permission("categories:write")),
    db: AsyncSession = Depends(get_db),
):
    category = Category(**data.model_dump())
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.get("/categories/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: uuid.UUID,
    current_user: User = Depends(require_permission("categories:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Category).options(selectinload(Category.children)).where(Category.id == category_id)
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )

    return CategoryResponse.model_validate(category)


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    current_user: User = Depends(require_permission("categories:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(category, field, value)

    await db.commit()
    await db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.delete("/categories/{category_id}", response_model=Message)
async def delete_category(
    category_id: uuid.UUID,
    current_user: User = Depends(require_permission("categories:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )

    # Check if has products
    result = await db.execute(select(func.count(Product.id)).where(Product.category_id == category_id))
    if result.scalar() > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar una categoría con productos asignados",
        )

    await db.delete(category)
    await db.commit()
    return Message(message="Categoría eliminada correctamente")


# Products
@router.get("", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    params: ProductListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("products:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Product).options(
        selectinload(Product.category).selectinload(Category.children),
        selectinload(Product.images),
    )

    if params.search:
        query = query.where(
            or_(
                Product.name.ilike(f"%{params.search}%"),
                Product.sku.ilike(f"%{params.search}%"),
                Product.barcode.ilike(f"%{params.search}%"),
            )
        )
    if params.category_id:
        query = query.where(Product.category_id == params.category_id)
    if params.is_active is not None:
        query = query.where(Product.is_active == params.is_active)
    if params.track_stock is not None:
        query = query.where(Product.track_stock == params.track_stock)
    if params.low_stock:
        query = query.where(
            and_(
                Product.track_stock == True,
                Product.stock_quantity <= Product.min_stock_level,
            )
        )
    if params.min_price is not None:
        query = query.where(Product.sale_price >= params.min_price)
    if params.max_price is not None:
        query = query.where(Product.sale_price <= params.max_price)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.offset(pagination.offset).limit(pagination.limit).order_by(Product.name)
    result = await db.execute(query)
    products = result.scalars().all()

    # Add computed fields
    product_responses = []
    for p in products:
        resp = ProductResponse.model_validate(p)
        resp.is_low_stock = p.is_low_stock
        resp.is_out_of_stock = p.is_out_of_stock
        product_responses.append(resp)

    return PaginatedResponse(
        items=product_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    current_user: User = Depends(require_permission("products:write")),
    db: AsyncSession = Depends(get_db),
):
    # Check SKU unique
    result = await db.execute(select(Product).where(Product.sku == data.sku))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El SKU ya existe",
        )

    # Check barcode unique if provided
    if data.barcode:
        result = await db.execute(select(Product).where(Product.barcode == data.barcode))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El código de barras ya existe",
            )

    images_data = data.images
    product_data = data.model_dump(exclude={"images"})

    product = Product(**product_data)
    db.add(product)
    await db.flush()

    # Add images
    for img_data in images_data:
        image = ProductImage(product_id=product.id, **img_data.model_dump())
        db.add(image)

    await db.commit()
    await db.refresh(product, attribute_names=["category", "images"])
    return ProductResponse.model_validate(product)


@router.get("/search", response_model=List[ProductResponse])
async def search_products(
    q: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(require_permission("products:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Product).options(
        selectinload(Product.category).selectinload(Category.children),
        selectinload(Product.images),
    ).where(
        and_(
            Product.is_active == True,
            or_(
                Product.name.ilike(f"%{q}%"),
                Product.sku.ilike(f"%{q}%"),
                Product.barcode.ilike(f"%{q}%"),
            ),
        )
    ).limit(limit)

    result = await db.execute(query)
    products = result.scalars().all()
    return [ProductResponse.model_validate(p) for p in products]


@router.get("/barcode/{barcode}", response_model=ProductResponse)
async def get_product_by_barcode(
    barcode: str,
    current_user: User = Depends(require_permission("products:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product).options(
            selectinload(Product.category).selectinload(Category.children),
            selectinload(Product.images),
        ).where(Product.barcode == barcode, Product.is_active == True)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    return ProductResponse.model_validate(product)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: uuid.UUID,
    current_user: User = Depends(require_permission("products:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.category).selectinload(Category.children),
            selectinload(Product.images),
        )
        .where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    resp = ProductResponse.model_validate(product)
    resp.is_low_stock = product.is_low_stock
    resp.is_out_of_stock = product.is_out_of_stock
    return resp


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: uuid.UUID,
    data: ProductUpdate,
    current_user: User = Depends(require_permission("products:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.category).selectinload(Category.children),
            selectinload(Product.images),
        )
        .where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    # Check SKU unique if changing
    if data.sku and data.sku != product.sku:
        result = await db.execute(select(Product).where(Product.sku == data.sku, Product.id != product_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El SKU ya existe",
            )

    # Check barcode unique if changing
    if data.barcode and data.barcode != product.barcode:
        result = await db.execute(select(Product).where(Product.barcode == data.barcode, Product.id != product_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El código de barras ya existe",
            )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product, attribute_names=["category", "images"])
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", response_model=Message)
async def delete_product(
    product_id: uuid.UUID,
    current_user: User = Depends(require_permission("products:delete")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    # Check if has sales
    result = await db.execute(select(func.count(SaleItem.id)).where(SaleItem.product_id == product_id))
    if result.scalar() > 0:
        # Soft delete
        product.is_active = False
        await db.commit()
        return Message(message="Producto desactivado (tiene ventas asociadas)")

    await db.delete(product)
    await db.commit()
    return Message(message="Producto eliminado correctamente")


# Stock Movements
@router.post("/stock/movements", response_model=StockMovementResponse, status_code=status.HTTP_201_CREATED)
async def create_stock_movement(
    data: StockMovementCreate,
    current_user: User = Depends(require_permission("stock:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Product).where(Product.id == data.product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    if not product.track_stock:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este producto no tiene control de stock",
        )

    previous_stock = product.stock_quantity

    if data.type in (StockMovementType.OUT, StockMovementType.RETURN):
        new_stock = previous_stock - data.quantity
        if new_stock < 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Stock insuficiente. Disponible: {previous_stock}",
            )
    else:
        new_stock = previous_stock + data.quantity

    product.stock_quantity = new_stock

    movement = StockMovement(
        product_id=data.product_id,
        type=data.type,
        quantity=data.quantity,
        reference_type=data.reference_type,
        reference_id=data.reference_id,
        user_id=current_user.id,
        notes=data.notes,
        previous_stock=previous_stock,
        new_stock=new_stock,
    )
    db.add(movement)
    await db.commit()
    await db.refresh(movement)

    return StockMovementResponse(
        id=movement.id,
        product_id=product.id,
        product_name=product.name,
        product_sku=product.sku,
        type=movement.type.value,
        quantity=movement.quantity,
        reference_type=movement.reference_type,
        reference_id=movement.reference_id,
        user_id=movement.user_id,
        user_name=current_user.full_name,
        notes=movement.notes,
        previous_stock=movement.previous_stock,
        new_stock=movement.new_stock,
        created_at=movement.created_at,
    )


@router.get("/stock/movements", response_model=PaginatedResponse[StockMovementResponse])
async def list_stock_movements(
    params: StockMovementListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("stock:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(StockMovement).options(
        selectinload(StockMovement.product),
        selectinload(StockMovement.user),
    )

    if params.product_id:
        query = query.where(StockMovement.product_id == params.product_id)
    if params.type:
        query = query.where(StockMovement.type == params.type)
    if params.reference_type:
        query = query.where(StockMovement.reference_type == params.reference_type)
    if params.user_id:
        query = query.where(StockMovement.user_id == params.user_id)
    if params.date_from:
        query = query.where(StockMovement.created_at >= params.date_from)
    if params.date_to:
        query = query.where(StockMovement.created_at <= params.date_to)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(StockMovement.created_at.desc())
    result = await db.execute(query)
    movements = result.scalars().all()

    movement_responses = []
    for m in movements:
        movement_responses.append(StockMovementResponse(
            id=m.id,
            product_id=m.product_id,
            product_name=m.product.name if m.product else "N/A",
            product_sku=m.product.sku if m.product else "N/A",
            type=m.type.value,
            quantity=m.quantity,
            reference_type=m.reference_type,
            reference_id=m.reference_id,
            user_id=m.user_id,
            user_name=m.user.full_name if m.user else "Sistema",
            notes=m.notes,
            previous_stock=m.previous_stock,
            new_stock=m.new_stock,
            created_at=m.created_at,
        ))

    return PaginatedResponse(
        items=movement_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("/stock/adjust", response_model=Message)
async def adjust_stock(
    data: StockAdjustmentRequest,
    current_user: User = Depends(require_permission("stock:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Product).where(Product.id == data.product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado",
        )

    if not product.track_stock:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este producto no tiene control de stock",
        )

    previous_stock = product.stock_quantity
    difference = data.new_quantity - previous_stock

    if difference == 0:
        return Message(message="El stock ya tiene ese valor")

    movement_type = StockMovementType.IN if difference > 0 else StockMovementType.OUT
    product.stock_quantity = data.new_quantity

    movement = StockMovement(
        product_id=product.id,
        type=StockMovementType.ADJUSTMENT,
        quantity=abs(difference),
        reference_type="adjustment",
        user_id=current_user.id,
        notes=data.reason,
        previous_stock=previous_stock,
        new_stock=data.new_quantity,
    )
    db.add(movement)
    await db.commit()

    return Message(message=f"Stock ajustado de {previous_stock} a {data.new_quantity}")


@router.post("/stock/bulk-adjust", response_model=Message)
async def bulk_adjust_stock(
    data: BulkStockUpdate,
    current_user: User = Depends(require_permission("stock:write")),
    db: AsyncSession = Depends(get_db),
):
    success = 0
    errors = []

    for update in data.updates:
        result = await db.execute(select(Product).where(Product.id == update.product_id))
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
            user_id=current_user.id,
            notes=update.reason,
            previous_stock=previous_stock,
            new_stock=update.new_quantity,
        )
        db.add(movement)
        success += 1

    await db.commit()

    if errors:
        return Message(message=f"Procesados: {success}, Errores: {len(errors)}. Detalles: {'; '.join(errors)}")

    return Message(message=f"Stock ajustado en {success} productos")
