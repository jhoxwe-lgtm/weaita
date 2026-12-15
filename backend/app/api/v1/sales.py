from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, text
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from decimal import Decimal
from datetime import datetime, date, timezone

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission, get_pagination, PaginationParams
from app.models.sale import Sale, SaleItem, Payment, Ticket, Client, Return, ReturnItem, PaymentMethod, PaymentStatus, SaleStatus
from app.models.user import User
from app.models.product import Product
from app.schemas.sale import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
    SaleItemCreate,
    SaleItemResponse,
    PaymentCreate,
    PaymentResponse,
    SaleCreate,
    SaleUpdate,
    SaleResponse,
    SaleListParams,
    ReturnItemCreate,
    ReturnCreate,
    ReturnUpdate,
    ReturnItemResponse,
    ReturnResponse,
    TicketResponse,
    PosProductSearch,
    PosProductResult,
)
from app.schemas.common import PaginatedResponse, Message

router = APIRouter()


# Clients
@router.get("/clients", response_model=PaginatedResponse[ClientResponse])
async def list_clients(
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("clients:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Client)

    if search:
        query = query.where(
            or_(
                Client.name.ilike(f"%{search}%"),
                Client.document_number.ilike(f"%{search}%"),
                Client.email.ilike(f"%{search}%"),
            )
        )
    if is_active is not None:
        query = query.where(Client.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(Client.name)
    result = await db.execute(query)
    clients = result.scalars().all()

    # Add computed fields
    client_responses = []
    for c in clients:
        resp = ClientResponse.model_validate(c)
        # Count sales and total spent
        sales_count = await db.scalar(select(func.count(Sale.id)).where(Sale.client_id == c.id))
        total_spent = await db.scalar(
            select(func.coalesce(func.sum(Sale.total), 0)).where(Sale.client_id == c.id)
        )
        resp.sale_count = sales_count or 0
        resp.total_spent = total_spent or Decimal("0")
        client_responses.append(resp)

    return PaginatedResponse(
        items=client_responses,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    data: ClientCreate,
    current_user: User = Depends(require_permission("clients:write")),
    db: AsyncSession = Depends(get_db),
):
    if data.document_number:
        result = await db.execute(select(Client).where(Client.document_number == data.document_number))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El número de documento ya existe",
            )

    if data.email:
        result = await db.execute(select(Client).where(Client.email == data.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya existe",
            )

    client = Client(**data.model_dump())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.get("/clients/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: uuid.UUID,
    current_user: User = Depends(require_permission("clients:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente no encontrado",
        )

    resp = ClientResponse.model_validate(client)
    sales_count = await db.scalar(select(func.count(Sale.id)).where(Sale.client_id == client.id))
    total_spent = await db.scalar(
        select(func.coalesce(func.sum(Sale.total), 0)).where(Sale.client_id == client.id)
    )
    resp.sale_count = sales_count or 0
    resp.total_spent = total_spent or Decimal("0")
    return resp


@router.patch("/clients/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: uuid.UUID,
    data: ClientUpdate,
    current_user: User = Depends(require_permission("clients:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente no encontrado",
        )

    if data.document_number and data.document_number != client.document_number:
        result = await db.execute(select(Client).where(Client.document_number == data.document_number, Client.id != client_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El número de documento ya existe",
            )

    if data.email and data.email != client.email:
        result = await db.execute(select(Client).where(Client.email == data.email, Client.id != client_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya existe",
            )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(client, field, value)

    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


# POS - Product Search
@router.post("/pos/search", response_model=List[PosProductResult])
async def pos_search_products(
    data: PosProductSearch,
    current_user: User = Depends(require_permission("sales:create")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Product).where(
        and_(
            Product.is_active == True,
            or_(
                Product.name.ilike(f"%{data.query}%"),
                Product.sku.ilike(f"%{data.query}%"),
                Product.barcode.ilike(f"%{data.query}%"),
            ),
        )
    ).limit(data.limit)

    result = await db.execute(query)
    products = result.scalars().all()

    return [
        PosProductResult(
            id=p.id,
            sku=p.sku,
            barcode=p.barcode,
            name=p.name,
            sale_price=p.sale_price,
            tax_rate=p.tax_rate,
            stock_quantity=p.stock_quantity,
            track_stock=p.track_stock,
            image_url=p.image_url,
        )
        for p in products
    ]


# Sales
@router.post("", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
async def create_sale(
    data: SaleCreate,
    current_user: User = Depends(require_permission("sales:create")),
    db: AsyncSession = Depends(get_db),
):
    # Validate client if provided
    if data.client_id:
        result = await db.execute(select(Client).where(Client.id == data.client_id, Client.is_active == True))
        client = result.scalar_one_or_none()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )

    # Validate products and check stock
    items_data = []
    subtotal = Decimal("0")
    tax_amount = Decimal("0")

    reserved_quantities = {}
    for item_data in data.items:
        # Lock stock rows for the duration of this transaction so concurrent
        # sales cannot both observe and spend the same inventory.
        result = await db.execute(
            select(Product)
            .where(Product.id == item_data.product_id)
            .with_for_update()
        )
        product = result.scalar_one_or_none()

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Producto {item_data.product_id} no encontrado",
            )

        if not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Producto {product.name} no está activo",
            )

        already_reserved = reserved_quantities.get(product.id, 0)
        if product.track_stock and product.stock_quantity - already_reserved < item_data.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Stock insuficiente para {product.name}. Disponible: {product.stock_quantity}",
            )

        reserved_quantities[product.id] = already_reserved + item_data.quantity

        line_subtotal = item_data.unit_price * item_data.quantity
        line_discount = item_data.discount * item_data.quantity
        line_tax = (line_subtotal - line_discount) * (item_data.tax_rate / 100)
        line_total = line_subtotal - line_discount + line_tax

        items_data.append({
            "product": product,
            "quantity": item_data.quantity,
            "unit_price": item_data.unit_price,
            "discount": item_data.discount,
            "tax_rate": item_data.tax_rate,
            "line_total": line_total,
        })

        subtotal += line_subtotal
        tax_amount += line_tax

    discount_amount = data.discount_amount
    total = subtotal - discount_amount + tax_amount

    # Validate payments total
    payments_total = sum(p.amount for p in data.payments)
    if payments_total < total - Decimal("0.01"):  # Allow small rounding differences
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El total de pagos ({payments_total}) es menor al total de la venta ({total})",
        )

    # Serialize daily number generation in PostgreSQL. The unique constraint
    # remains the final safeguard, while the transaction lock prevents normal
    # concurrent requests from calculating the same number.
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"), {"lock_key": f"sale-number:{today}"})
    count = await db.scalar(
        select(func.count(Sale.id)).where(Sale.sale_number.like(f"V-{today}-%"))
    ) or 0
    sale_number = f"V-{today}-{count + 1:06d}"

    # Create sale
    sale = Sale(
        sale_number=sale_number,
        client_id=data.client_id,
        user_id=current_user.id,
        subtotal=subtotal,
        tax_amount=tax_amount,
        discount_amount=discount_amount,
        total=total,
        payment_status=PaymentStatus.PAID if payments_total >= total else PaymentStatus.PARTIAL,
        sale_status=SaleStatus.COMPLETED,
        notes=data.notes,
    )
    db.add(sale)
    await db.flush()

    # Create sale items and update stock
    for item_data in items_data:
        product = item_data["product"]
        quantity = item_data["quantity"]

        sale_item = SaleItem(
            sale_id=sale.id,
            product_id=product.id,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=item_data["unit_price"],
            quantity=quantity,
            discount=item_data["discount"],
            tax_rate=item_data["tax_rate"],
            line_total=item_data["line_total"],
        )
        db.add(sale_item)

        # Update stock
        if product.track_stock:
            previous_stock = product.stock_quantity
            product.stock_quantity -= quantity

            from app.models.product import StockMovement, StockMovementType
            movement = StockMovement(
                product_id=product.id,
                type=StockMovementType.OUT,
                quantity=quantity,
                reference_type="sale",
                reference_id=sale.id,
                user_id=current_user.id,
                previous_stock=previous_stock,
                new_stock=product.stock_quantity,
            )
            db.add(movement)

    # Create payments
    for payment_data in data.payments:
        payment = Payment(
            sale_id=sale.id,
            method=payment_data.method,
            amount=payment_data.amount,
            reference=payment_data.reference,
            received_amount=payment_data.received_amount,
            change_amount=max(Decimal("0"), (payment_data.received_amount or Decimal("0")) - payment_data.amount)
            if payment_data.method == PaymentMethod.CASH
            else None,
        )
        db.add(payment)

    # Load all relationships needed to build the ticket before the single
    # transaction commit. A second commit could leave a sale without a ticket.
    await db.flush()
    await db.refresh(sale, attribute_names=["items", "payments", "client"])

    # Generate ticket (simplified)
    ticket_number = f"T-{sale_number[2:]}"
    ticket = Ticket(
        sale_id=sale.id,
        ticket_number=ticket_number,
        content_json={
            "sale_number": sale.sale_number,
            "date": sale.created_at.isoformat(),
            "client": sale.client.name if sale.client else "Consumidor Final",
            "items": [
                {
                    "name": item.product_name,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price),
                    "total": float(item.line_total),
                }
                for item in sale.items
            ],
            "subtotal": float(sale.subtotal),
            "tax": float(sale.tax_amount),
            "discount": float(sale.discount_amount),
            "total": float(sale.total),
            "payments": [
                {"method": p.method, "amount": float(p.amount)}
                for p in sale.payments
            ],
        },
    )
    db.add(ticket)
    await db.commit()

    return SaleResponse.model_validate(sale)


@router.get("", response_model=PaginatedResponse[SaleResponse])
async def list_sales(
    params: SaleListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("sales:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Sale).options(
        selectinload(Sale.client),
        selectinload(Sale.user),
        selectinload(Sale.items),
        selectinload(Sale.payments),
    )

    if params.search:
        query = query.where(Sale.sale_number.ilike(f"%{params.search}%"))
    if params.client_id:
        query = query.where(Sale.client_id == params.client_id)
    if params.user_id:
        query = query.where(Sale.user_id == params.user_id)
    if params.payment_status:
        query = query.where(Sale.payment_status == params.payment_status)
    if params.sale_status:
        query = query.where(Sale.sale_status == params.sale_status)
    if params.date_from:
        query = query.where(Sale.created_at >= params.date_from)
    if params.date_to:
        query = query.where(Sale.created_at <= params.date_to)
    if params.min_total is not None:
        query = query.where(Sale.total >= params.min_total)
    if params.max_total is not None:
        query = query.where(Sale.total <= params.max_total)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(Sale.created_at.desc())
    result = await db.execute(query)
    sales = result.scalars().all()

    return PaginatedResponse(
        items=[SaleResponse.model_validate(s) for s in sales],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/returns", response_model=PaginatedResponse[ReturnResponse])
async def list_returns(
    status_filter: Optional[str] = Query(None, alias="status"),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("returns:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Return).options(
        selectinload(Return.sale),
        selectinload(Return.user),
        selectinload(Return.items).selectinload(ReturnItem.sale_item),
    )

    if status_filter:
        query = query.where(Return.status == status_filter)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(Return.created_at.desc())
    result = await db.execute(query)
    returns = result.scalars().all()

    return PaginatedResponse(
        items=[ReturnResponse.model_validate(r) for r in returns],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/{sale_id}", response_model=SaleResponse)
async def get_sale(
    sale_id: uuid.UUID,
    current_user: User = Depends(require_permission("sales:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Sale)
        .options(
            selectinload(Sale.client),
            selectinload(Sale.user),
            selectinload(Sale.items),
            selectinload(Sale.payments),
            selectinload(Sale.ticket),
        )
        .where(Sale.id == sale_id)
    )
    sale = result.scalar_one_or_none()

    if not sale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venta no encontrada",
        )

    return SaleResponse.model_validate(sale)


@router.patch("/{sale_id}", response_model=SaleResponse)
async def update_sale(
    sale_id: uuid.UUID,
    data: SaleUpdate,
    current_user: User = Depends(require_permission("sales:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Sale).where(Sale.id == sale_id))
    sale = result.scalar_one_or_none()

    if not sale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venta no encontrada",
        )

    if sale.sale_status == SaleStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede modificar una venta cancelada",
        )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(sale, field, value)

    await db.commit()
    await db.refresh(sale)
    return SaleResponse.model_validate(sale)


@router.post("/{sale_id}/cancel", response_model=Message)
async def cancel_sale(
    sale_id: uuid.UUID,
    current_user: User = Depends(require_permission("sales:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Sale).options(selectinload(Sale.items)).where(Sale.id == sale_id)
    )
    sale = result.scalar_one_or_none()

    if not sale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venta no encontrada",
        )

    if sale.sale_status == SaleStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La venta ya está cancelada",
        )

    if sale.sale_status == SaleStatus.RETURNED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede cancelar una venta devuelta",
        )

    # Restore stock
    for item in sale.items:
        if item.product_id:
            product_result = await db.execute(select(Product).where(Product.id == item.product_id))
            product = product_result.scalar_one_or_none()
            if product and product.track_stock:
                previous_stock = product.stock_quantity
                product.stock_quantity += item.quantity

                from app.models.product import StockMovement, StockMovementType
                movement = StockMovement(
                    product_id=product.id,
                    type=StockMovementType.RETURN,
                    quantity=item.quantity,
                    reference_type="sale_cancel",
                    reference_id=sale.id,
                    user_id=current_user.id,
                    notes=f"Cancelación de venta {sale.sale_number}",
                    previous_stock=previous_stock,
                    new_stock=product.stock_quantity,
                )
                db.add(movement)

    sale.sale_status = SaleStatus.CANCELLED
    sale.payment_status = PaymentStatus.REFUNDED
    await db.commit()

    return Message(message="Venta cancelada y stock restaurado")


# Returns
@router.post("/returns", response_model=ReturnResponse, status_code=status.HTTP_201_CREATED)
async def create_return(
    data: ReturnCreate,
    current_user: User = Depends(require_permission("returns:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Sale).options(selectinload(Sale.items)).where(Sale.id == data.sale_id)
    )
    sale = result.scalar_one_or_none()

    if not sale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venta no encontrada",
        )

    if sale.sale_status == SaleStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede devolver una venta cancelada",
        )

    return_items = []
    total_refund = Decimal("0")

    for item_data in data.items:
        sale_item = next((i for i in sale.items if i.id == item_data.sale_item_id), None)
        if not sale_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Item de venta {item_data.sale_item_id} no encontrado",
            )

        if item_data.quantity > sale_item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cantidad a devolver mayor a la vendida para {sale_item.product_name}",
            )

        # Check if already returned
        existing_returns = await db.scalar(
            select(func.coalesce(func.sum(ReturnItem.quantity), 0))
            .join(Return, Return.id == ReturnItem.return_id)
            .where(
                ReturnItem.sale_item_id == item_data.sale_item_id,
                Return.status.in_(["approved", "completed"]),
            )
        )
        already_returned = existing_returns or 0
        available_to_return = sale_item.quantity - already_returned

        if item_data.quantity > available_to_return:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Solo se pueden devolver {available_to_return} unidades de {sale_item.product_name}",
            )

        return_items.append({
            "sale_item": sale_item,
            "quantity": item_data.quantity,
            "refund_amount": item_data.refund_amount,
        })
        total_refund += item_data.refund_amount

    # Create return
    return_obj = Return(
        sale_id=sale.id,
        user_id=current_user.id,
        reason=data.reason,
        status="pending",
        refund_amount=total_refund,
        notes=data.notes,
    )
    db.add(return_obj)
    await db.flush()

    for ri in return_items:
        return_item = ReturnItem(
            return_id=return_obj.id,
            sale_item_id=ri["sale_item"].id,
            quantity=ri["quantity"],
            refund_amount=ri["refund_amount"],
        )
        db.add(return_item)

    await db.commit()
    await db.refresh(return_obj, attribute_names=["items", "sale"])

    return ReturnResponse.model_validate(return_obj)


@router.patch("/returns/{return_id}", response_model=ReturnResponse)
async def update_return(
    return_id: uuid.UUID,
    data: ReturnUpdate,
    current_user: User = Depends(require_permission("returns:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Return).options(selectinload(Return.items).selectinload(ReturnItem.sale_item)).where(Return.id == return_id)
    )
    return_obj = result.scalar_one_or_none()

    if not return_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Devolución no encontrada",
        )

    if data.status and data.status != return_obj.status:
        if return_obj.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede modificar una devolución completada",
            )

        if data.status == "completed":
            # Process return - restore stock
            for item in return_obj.items:
                if item.sale_item.product_id:
                    product_result = await db.execute(select(Product).where(Product.id == item.sale_item.product_id))
                    product = product_result.scalar_one_or_none()
                    if product and product.track_stock:
                        previous_stock = product.stock_quantity
                        product.stock_quantity += item.quantity

                        from app.models.product import StockMovement, StockMovementType
                        movement = StockMovement(
                            product_id=product.id,
                            type=StockMovementType.RETURN,
                            quantity=item.quantity,
                            reference_type="return",
                            reference_id=return_obj.id,
                            user_id=current_user.id,
                            notes=f"Devolución {return_obj.id}",
                            previous_stock=previous_stock,
                            new_stock=product.stock_quantity,
                        )
                        db.add(movement)

            return_obj.processed_at = datetime.now(timezone.utc)

        return_obj.status = data.status

    if data.notes is not None:
        return_obj.notes = data.notes

    await db.commit()
    await db.refresh(return_obj)
    return ReturnResponse.model_validate(return_obj)


# Ticket
@router.get("/{sale_id}/ticket", response_model=TicketResponse)
async def get_ticket(
    sale_id: uuid.UUID,
    current_user: User = Depends(require_permission("sales:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Ticket).where(Ticket.sale_id == sale_id))
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket no encontrado",
        )

    return TicketResponse.model_validate(ticket)


@router.post("/{sale_id}/ticket/reprint", response_model=TicketResponse)
async def reprint_ticket(
    sale_id: uuid.UUID,
    current_user: User = Depends(require_permission("sales:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Ticket).where(Ticket.sale_id == sale_id))
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket no encontrado",
        )

    ticket.reprint_count += 1
    ticket.printed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(ticket)

    # TODO: Send to printer

    return TicketResponse.model_validate(ticket)
