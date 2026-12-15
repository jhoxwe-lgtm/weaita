from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from decimal import Decimal
from datetime import date, datetime, timezone

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission, get_pagination, PaginationParams
from app.models.purchase import Supplier, PurchaseOrder, PurchaseOrderItem, PurchaseReceipt, PurchaseReceiptItem, PurchaseOrderStatus
from app.models.user import User
from app.models.product import Product, StockMovement, StockMovementType
from app.schemas.purchase import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
    SupplierListParams,
    PurchaseOrderItemCreate,
    PurchaseOrderItemUpdate,
    PurchaseOrderItemResponse,
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
    PurchaseOrderResponse,
    PurchaseOrderListParams,
    ReceiveItemsRequest,
    ReceiveItemRequest,
    PurchaseReceiptItemResponse,
    PurchaseReceiptResponse,
    PurchaseReceiptListParams,
)
from app.schemas.common import PaginatedResponse, Message

router = APIRouter()


# Suppliers
@router.get("/suppliers", response_model=PaginatedResponse[SupplierResponse])
async def list_suppliers(
    params: SupplierListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("suppliers:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Supplier)

    if params.search:
        query = query.where(
            or_(
                Supplier.name.ilike(f"%{params.search}%"),
                Supplier.contact_person.ilike(f"%{params.search}%"),
                Supplier.email.ilike(f"%{params.search}%"),
                Supplier.tax_id.ilike(f"%{params.search}%"),
            )
        )
    if params.is_active is not None:
        query = query.where(Supplier.is_active == params.is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(Supplier.name)
    result = await db.execute(query)
    suppliers = result.scalars().all()

    # Add computed fields
    supplier_responses = []
    for s in suppliers:
        resp = SupplierResponse.model_validate(s)
        order_count = await db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.supplier_id == s.id))
        total_purchased = await db.scalar(
            select(func.coalesce(func.sum(PurchaseOrder.total), 0)).where(PurchaseOrder.supplier_id == s.id)
        )
        resp.order_count = order_count or 0
        resp.total_purchased = total_purchased or Decimal("0")
        supplier_responses.append(resp)

    return PaginatedResponse(
        items=supplier_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    data: SupplierCreate,
    current_user: User = Depends(require_permission("suppliers:write")),
    db: AsyncSession = Depends(get_db),
):
    if data.tax_id:
        result = await db.execute(select(Supplier).where(Supplier.tax_id == data.tax_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El ID fiscal ya existe",
            )

    if data.email:
        result = await db.execute(select(Supplier).where(Supplier.email == data.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya existe",
            )

    supplier = Supplier(**data.model_dump())
    db.add(supplier)
    await db.commit()
    await db.refresh(supplier)
    return SupplierResponse.model_validate(supplier)


@router.get("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: uuid.UUID,
    current_user: User = Depends(require_permission("suppliers:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Supplier).where(Supplier.id == supplier_id))
    supplier = result.scalar_one_or_none()

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proveedor no encontrado",
        )

    resp = SupplierResponse.model_validate(supplier)
    order_count = await db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.supplier_id == supplier.id))
    total_purchased = await db.scalar(
        select(func.coalesce(func.sum(PurchaseOrder.total), 0)).where(PurchaseOrder.supplier_id == supplier.id)
    )
    resp.order_count = order_count or 0
    resp.total_purchased = total_purchased or Decimal("0")
    return resp


@router.patch("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: uuid.UUID,
    data: SupplierUpdate,
    current_user: User = Depends(require_permission("suppliers:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Supplier).where(Supplier.id == supplier_id))
    supplier = result.scalar_one_or_none()

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proveedor no encontrado",
        )

    if data.tax_id and data.tax_id != supplier.tax_id:
        result = await db.execute(select(Supplier).where(Supplier.tax_id == data.tax_id, Supplier.id != supplier_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El ID fiscal ya existe",
            )

    if data.email and data.email != supplier.email:
        result = await db.execute(select(Supplier).where(Supplier.email == data.email, Supplier.id != supplier_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya existe",
            )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(supplier, field, value)

    await db.commit()
    await db.refresh(supplier)
    return SupplierResponse.model_validate(supplier)


# Purchase Orders
@router.get("/orders", response_model=PaginatedResponse[PurchaseOrderResponse])
async def list_purchase_orders(
    params: PurchaseOrderListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("purchases:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(PurchaseOrder).options(
        selectinload(PurchaseOrder.supplier),
        selectinload(PurchaseOrder.user),
        selectinload(PurchaseOrder.items),
    )

    if params.search:
        query = query.where(PurchaseOrder.order_number.ilike(f"%{params.search}%"))
    if params.supplier_id:
        query = query.where(PurchaseOrder.supplier_id == params.supplier_id)
    if params.user_id:
        query = query.where(PurchaseOrder.user_id == params.user_id)
    if params.status:
        query = query.where(PurchaseOrder.status == params.status)
    if params.date_from:
        query = query.where(PurchaseOrder.created_at >= params.date_from)
    if params.date_to:
        query = query.where(PurchaseOrder.created_at <= params.date_to)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(PurchaseOrder.created_at.desc())
    result = await db.execute(query)
    orders = result.scalars().all()

    return PaginatedResponse(
        items=[PurchaseOrderResponse.model_validate(o) for o in orders],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("/orders", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_purchase_order(
    data: PurchaseOrderCreate,
    current_user: User = Depends(require_permission("purchases:write")),
    db: AsyncSession = Depends(get_db),
):
    # Validate supplier
    result = await db.execute(select(Supplier).where(Supplier.id == data.supplier_id, Supplier.is_active == True))
    supplier = result.scalar_one_or_none()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proveedor no encontrado o inactivo",
        )

    items_data = []
    subtotal = Decimal("0")
    tax_amount = Decimal("0")

    for item_data in data.items:
        if item_data.product_id:
            result = await db.execute(select(Product).where(Product.id == item_data.product_id))
            product = result.scalar_one_or_none()
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Producto {item_data.product_id} no encontrado",
                )

        line_total = item_data.unit_cost * item_data.quantity_ordered
        line_tax = line_total * (item_data.tax_rate / 100)

        items_data.append({
            **item_data.model_dump(),
            "line_total": line_total + line_tax,
        })
        subtotal += line_total
        tax_amount += line_tax

    total = subtotal + tax_amount

    # Generate order number
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    count = await db.scalar(
        select(func.count(PurchaseOrder.id)).where(PurchaseOrder.order_number.like(f"OC-{today}-%"))
    ) or 0
    order_number = f"OC-{today}-{count + 1:06d}"

    order = PurchaseOrder(
        order_number=order_number,
        supplier_id=data.supplier_id,
        user_id=current_user.id,
        status=PurchaseOrderStatus.DRAFT,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total=total,
        expected_date=data.expected_date,
        notes=data.notes,
    )
    db.add(order)
    await db.flush()

    for item_data in items_data:
        item = PurchaseOrderItem(
            purchase_order_id=order.id,
            **item_data,
        )
        db.add(item)

    await db.commit()
    await db.refresh(order, attribute_names=["supplier", "user", "items"])
    return PurchaseOrderResponse.model_validate(order)


@router.get("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(
    order_id: uuid.UUID,
    current_user: User = Depends(require_permission("purchases:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PurchaseOrder)
        .options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.user),
            selectinload(PurchaseOrder.items),
            selectinload(PurchaseOrder.receipts),
        )
        .where(PurchaseOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de compra no encontrada",
        )

    return PurchaseOrderResponse.model_validate(order)


@router.patch("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def update_purchase_order(
    order_id: uuid.UUID,
    data: PurchaseOrderUpdate,
    current_user: User = Depends(require_permission("purchases:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PurchaseOrder).options(selectinload(PurchaseOrder.items)).where(PurchaseOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de compra no encontrada",
        )

    if order.status in (PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede modificar una orden en estado {order.status.value}",
        )

    if data.supplier_id and data.supplier_id != order.supplier_id:
        result = await db.execute(select(Supplier).where(Supplier.id == data.supplier_id, Supplier.is_active == True))
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proveedor no encontrado o inactivo",
            )

    if data.items is not None:
        # Delete existing items
        for item in order.items:
            await db.delete(item)

        items_data = []
        subtotal = Decimal("0")
        tax_amount = Decimal("0")

        for item_data in data.items:
            line_total = item_data.unit_cost * item_data.quantity_ordered
            line_tax = line_total * (item_data.tax_rate / 100)

            items_data.append({
                **item_data.model_dump(exclude_unset=True),
                "line_total": line_total + line_tax,
            })
            subtotal += line_total
            tax_amount += line_tax

        order.subtotal = subtotal
        order.tax_amount = tax_amount
        order.total = subtotal + tax_amount

        for item_data in items_data:
            item = PurchaseOrderItem(
                purchase_order_id=order.id,
                **item_data,
            )
            db.add(item)

    if data.expected_date is not None:
        order.expected_date = data.expected_date
    if data.notes is not None:
        order.notes = data.notes
    if data.status is not None:
        order.status = data.status

    await db.commit()
    await db.refresh(order, attribute_names=["supplier", "user", "items"])
    return PurchaseOrderResponse.model_validate(order)


@router.post("/orders/{order_id}/send", response_model=Message)
async def send_purchase_order(
    order_id: uuid.UUID,
    current_user: User = Depends(require_permission("purchases:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == order_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de compra no encontrada",
        )

    if order.status != PurchaseOrderStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se pueden enviar órdenes en estado borrador",
        )

    order.status = PurchaseOrderStatus.SENT
    await db.commit()

    # TODO: Send email to supplier

    return Message(message="Orden de compra enviada al proveedor")


# Receive Items
@router.post("/orders/{order_id}/receive", response_model=PurchaseReceiptResponse)
async def receive_purchase_order(
    order_id: uuid.UUID,
    data: ReceiveItemsRequest,
    current_user: User = Depends(require_permission("purchases:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PurchaseOrder).options(selectinload(PurchaseOrder.items)).where(PurchaseOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de compra no encontrada",
        )

    if order.status == PurchaseOrderStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede recibir una orden cancelada",
        )

    if order.status == PurchaseOrderStatus.RECEIVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La orden ya está completamente recibida",
        )

    # Validate items
    receive_items = []
    for receive_data in data.items:
        order_item = next((i for i in order.items if i.id == receive_data.purchase_order_item_id), None)
        if not order_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Item de orden {receive_data.purchase_order_item_id} no encontrado",
            )

        if receive_data.quantity_received > order_item.quantity_pending:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cantidad a recibir mayor a la pendiente para {order_item.product_name}",
            )

        receive_items.append({
            "order_item": order_item,
            "quantity_received": receive_data.quantity_received,
            "unit_cost": receive_data.unit_cost,
        })

    # Generate receipt number
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    count = await db.scalar(
        select(func.count(PurchaseReceipt.id)).where(PurchaseReceipt.receipt_number.like(f"RC-{today}-%"))
    ) or 0
    receipt_number = f"RC-{today}-{count + 1:06d}"

    # Create receipt
    receipt = PurchaseReceipt(
        purchase_order_id=order.id,
        user_id=current_user.id,
        receipt_number=receipt_number,
        notes=data.notes,
    )
    db.add(receipt)
    await db.flush()

    all_received = True
    for ri in receive_items:
        order_item = ri["order_item"]
        qty = ri["quantity_received"]
        cost = ri["unit_cost"]

        # Create receipt item
        receipt_item = PurchaseReceiptItem(
            purchase_receipt_id=receipt.id,
            purchase_order_item_id=order_item.id,
            quantity_received=qty,
            unit_cost=cost,
        )
        db.add(receipt_item)

        # Update order item
        order_item.quantity_received += qty

        # Update product stock and cost
        if order_item.product_id:
            result = await db.execute(select(Product).where(Product.id == order_item.product_id))
            product = result.scalar_one_or_none()
            if product:
                previous_stock = product.stock_quantity
                product.stock_quantity += qty

                # Update cost price with weighted average
                if product.stock_quantity > 0:
                    total_cost = (product.cost_price * previous_stock) + (cost * qty)
                    product.cost_price = total_cost / product.stock_quantity

                movement = StockMovement(
                    product_id=product.id,
                    type=StockMovementType.IN,
                    quantity=qty,
                    reference_type="purchase_receipt",
                    reference_id=receipt.id,
                    user_id=current_user.id,
                    notes=f"Recepción OC {order.order_number}",
                    previous_stock=previous_stock,
                    new_stock=product.stock_quantity,
                )
                db.add(movement)

        if order_item.quantity_pending > 0:
            all_received = False

    # Update order status
    if all_received:
        order.status = PurchaseOrderStatus.RECEIVED
    elif order.status == PurchaseOrderStatus.DRAFT or order.status == PurchaseOrderStatus.SENT:
        order.status = PurchaseOrderStatus.PARTIAL
    elif order.status == PurchaseOrderStatus.CONFIRMED:
        order.status = PurchaseOrderStatus.PARTIAL

    await db.commit()
    await db.refresh(receipt, attribute_names=["items", "purchase_order", "user"])
    return PurchaseReceiptResponse.model_validate(receipt)


# Purchase Receipts
@router.get("/receipts", response_model=PaginatedResponse[PurchaseReceiptResponse])
async def list_purchase_receipts(
    params: PurchaseReceiptListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("purchases:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(PurchaseReceipt).options(
        selectinload(PurchaseReceipt.purchase_order).selectinload(PurchaseOrder.supplier),
        selectinload(PurchaseReceipt.user),
        selectinload(PurchaseReceipt.items).selectinload(PurchaseReceiptItem.purchase_order_item),
    )

    if params.purchase_order_id:
        query = query.where(PurchaseReceipt.purchase_order_id == params.purchase_order_id)
    if params.date_from:
        query = query.where(PurchaseReceipt.received_date >= params.date_from)
    if params.date_to:
        query = query.where(PurchaseReceipt.received_date <= params.date_to)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(PurchaseReceipt.received_date.desc())
    result = await db.execute(query)
    receipts = result.scalars().all()

    return PaginatedResponse(
        items=[PurchaseReceiptResponse.model_validate(r) for r in receipts],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/receipts/{receipt_id}", response_model=PurchaseReceiptResponse)
async def get_purchase_receipt(
    receipt_id: uuid.UUID,
    current_user: User = Depends(require_permission("purchases:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PurchaseReceipt)
        .options(
            selectinload(PurchaseReceipt.purchase_order).selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseReceipt.user),
            selectinload(PurchaseReceipt.items).selectinload(PurchaseReceiptItem.purchase_order_item),
        )
        .where(PurchaseReceipt.id == receipt_id)
    )
    receipt = result.scalar_one_or_none()

    if not receipt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recepción no encontrada",
        )

    return PurchaseReceiptResponse.model_validate(receipt)