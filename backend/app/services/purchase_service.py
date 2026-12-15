from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from decimal import Decimal
from datetime import datetime, timezone, date
import uuid

from app.models.purchase import Supplier, PurchaseOrder, PurchaseOrderItem, PurchaseReceipt, PurchaseReceiptItem, PurchaseOrderStatus
from app.models.product import Product, StockMovement, StockMovementType
from app.schemas.purchase import (
    SupplierCreate,
    SupplierUpdate,
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
    ReceiveItemsRequest,
    ReceiveItemRequest,
)


class PurchaseService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # Suppliers
    async def create_supplier(self, data: SupplierCreate) -> Supplier:
        if data.tax_id:
            result = await self.db.execute(select(Supplier).where(Supplier.tax_id == data.tax_id))
            if result.scalar_one_or_none():
                raise ValueError("El ID fiscal ya existe")

        if data.email:
            result = await self.db.execute(select(Supplier).where(Supplier.email == data.email))
            if result.scalar_one_or_none():
                raise ValueError("El email ya existe")

        supplier = Supplier(**data.model_dump())
        self.db.add(supplier)
        await self.db.commit()
        await self.db.refresh(supplier)
        return supplier

    async def get_supplier(self, supplier_id: uuid.UUID) -> Supplier | None:
        result = await self.db.execute(select(Supplier).where(Supplier.id == supplier_id))
        return result.scalar_one_or_none()

    async def update_supplier(self, supplier_id: uuid.UUID, data: SupplierUpdate) -> Supplier | None:
        result = await self.db.execute(select(Supplier).where(Supplier.id == supplier_id))
        supplier = result.scalar_one_or_none()
        if not supplier:
            return None

        if data.tax_id and data.tax_id != supplier.tax_id:
            result = await self.db.execute(select(Supplier).where(Supplier.tax_id == data.tax_id, Supplier.id != supplier_id))
            if result.scalar_one_or_none():
                raise ValueError("El ID fiscal ya existe")

        if data.email and data.email != supplier.email:
            result = await self.db.execute(select(Supplier).where(Supplier.email == data.email, Supplier.id != supplier_id))
            if result.scalar_one_or_none():
                raise ValueError("El email ya existe")

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(supplier, field, value)

        await self.db.commit()
        await self.db.refresh(supplier)
        return supplier

    # Purchase Orders
    async def create_purchase_order(self, data: PurchaseOrderCreate, user_id: uuid.UUID) -> PurchaseOrder:
        # Validate supplier
        result = await self.db.execute(select(Supplier).where(Supplier.id == data.supplier_id, Supplier.is_active == True))
        supplier = result.scalar_one_or_none()
        if not supplier:
            raise ValueError("Proveedor no encontrado o inactivo")

        items_data = []
        subtotal = Decimal("0")
        tax_amount = Decimal("0")

        for item_data in data.items:
            if item_data.product_id:
                result = await self.db.execute(select(Product).where(Product.id == item_data.product_id))
                product = result.scalar_one_or_none()
                if not product:
                    raise ValueError(f"Producto {item_data.product_id} no encontrado")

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
        count = await self.db.scalar(
            select(func.count(PurchaseOrder.id)).where(PurchaseOrder.order_number.like(f"OC-{today}-%"))
        ) or 0
        order_number = f"OC-{today}-{count + 1:06d}"

        order = PurchaseOrder(
            order_number=order_number,
            supplier_id=data.supplier_id,
            user_id=user_id,
            status=PurchaseOrderStatus.DRAFT,
            subtotal=subtotal,
            tax_amount=tax_amount,
            total=total,
            expected_date=data.expected_date,
            notes=data.notes,
        )
        self.db.add(order)
        await self.db.flush()

        for item_data in items_data:
            item = PurchaseOrderItem(
                purchase_order_id=order.id,
                **item_data,
            )
            self.db.add(item)

        await self.db.commit()
        await self.db.refresh(order, attribute_names=["supplier", "user", "items"])
        return order

    async def get_purchase_order(self, order_id: uuid.UUID) -> PurchaseOrder | None:
        result = await self.db.execute(
            select(PurchaseOrder)
            .options(
                selectinload(PurchaseOrder.supplier),
                selectinload(PurchaseOrder.user),
                selectinload(PurchaseOrder.items),
                selectinload(PurchaseOrder.receipts),
            )
            .where(PurchaseOrder.id == order_id)
        )
        return result.scalar_one_or_none()

    async def update_purchase_order(self, order_id: uuid.UUID, data: PurchaseOrderUpdate) -> PurchaseOrder | None:
        result = await self.db.execute(
            select(PurchaseOrder).options(selectinload(PurchaseOrder.items)).where(PurchaseOrder.id == order_id)
        )
        order = result.scalar_one_or_none()

        if not order:
            return None

        if order.status in (PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.CANCELLED):
            raise ValueError(f"No se puede modificar una orden en estado {order.status.value}")

        if data.supplier_id and data.supplier_id != order.supplier_id:
            result = await self.db.execute(select(Supplier).where(Supplier.id == data.supplier_id, Supplier.is_active == True))
            if not result.scalar_one_or_none():
                raise ValueError("Proveedor no encontrado o inactivo")

        if data.items is not None:
            # Delete existing items
            for item in order.items:
                await self.db.delete(item)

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
                self.db.add(item)

        if data.expected_date is not None:
            order.expected_date = data.expected_date
        if data.notes is not None:
            order.notes = data.notes
        if data.status is not None:
            order.status = data.status

        await self.db.commit()
        await self.db.refresh(order, attribute_names=["supplier", "user", "items"])
        return order

    async def send_purchase_order(self, order_id: uuid.UUID) -> PurchaseOrder:
        result = await self.db.execute(select(PurchaseOrder).where(PurchaseOrder.id == order_id))
        order = result.scalar_one_or_none()

        if not order:
            raise ValueError("Orden de compra no encontrada")

        if order.status != PurchaseOrderStatus.DRAFT:
            raise ValueError("Solo se pueden enviar órdenes en estado borrador")

        order.status = PurchaseOrderStatus.SENT
        await self.db.commit()
        await self.db.refresh(order)

        # TODO: Send email to supplier

        return order

    # Receive Items
    async def receive_purchase_order(
        self,
        order_id: uuid.UUID,
        data: ReceiveItemsRequest,
        user_id: uuid.UUID,
    ) -> PurchaseReceipt:
        result = await self.db.execute(
            select(PurchaseOrder).options(selectinload(PurchaseOrder.items)).where(PurchaseOrder.id == order_id)
        )
        order = result.scalar_one_or_none()

        if not order:
            raise ValueError("Orden de compra no encontrada")

        if order.status == PurchaseOrderStatus.CANCELLED:
            raise ValueError("No se puede recibir una orden cancelada")

        if order.status == PurchaseOrderStatus.RECEIVED:
            raise ValueError("La orden ya está completamente recibida")

        # Validate items
        receive_items = []
        for receive_data in data.items:
            order_item = next((i for i in order.items if i.id == receive_data.purchase_order_item_id), None)
            if not order_item:
                raise ValueError(f"Item de orden {receive_data.purchase_order_item_id} no encontrado")

            if receive_data.quantity_received > order_item.quantity_pending:
                raise ValueError(f"Cantidad a recibir mayor a la pendiente para {order_item.product_name}")

            receive_items.append({
                "order_item": order_item,
                "quantity_received": receive_data.quantity_received,
                "unit_cost": receive_data.unit_cost,
            })

        # Generate receipt number
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        count = await self.db.scalar(
            select(func.count(PurchaseReceipt.id)).where(PurchaseReceipt.receipt_number.like(f"RC-{today}-%"))
        ) or 0
        receipt_number = f"RC-{today}-{count + 1:06d}"

        # Create receipt
        receipt = PurchaseReceipt(
            purchase_order_id=order.id,
            user_id=user_id,
            receipt_number=receipt_number,
            notes=data.notes,
        )
        self.db.add(receipt)
        await self.db.flush()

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
            self.db.add(receipt_item)

            # Update order item
            order_item.quantity_received += qty

            # Update product stock and cost
            if order_item.product_id:
                result = await self.db.execute(select(Product).where(Product.id == order_item.product_id))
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
                        user_id=user_id,
                        notes=f"Recepción OC {order.order_number}",
                        previous_stock=previous_stock,
                        new_stock=product.stock_quantity,
                    )
                    self.db.add(movement)

            if order_item.quantity_pending > 0:
                all_received = False

        # Update order status
        if all_received:
            order.status = PurchaseOrderStatus.RECEIVED
        elif order.status in (PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.SENT, PurchaseOrderStatus.CONFIRMED):
            order.status = PurchaseOrderStatus.PARTIAL

        await self.db.commit()
        await self.db.refresh(receipt, attribute_names=["items", "purchase_order", "user"])
        return receipt