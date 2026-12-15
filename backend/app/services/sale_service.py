from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from decimal import Decimal
from datetime import datetime, timezone
import uuid

from app.models.sale import Sale, SaleItem, Payment, Ticket, Client, Return, ReturnItem, PaymentMethod, PaymentStatus, SaleStatus
from app.models.product import Product, StockMovement, StockMovementType
from app.schemas.sale import SaleCreate, SaleUpdate, ReturnCreate, ReturnUpdate


class SaleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_sale(self, data: SaleCreate, user_id: uuid.UUID) -> Sale:
        # Validate client if provided
        if data.client_id:
            result = await self.db.execute(select(Client).where(Client.id == data.client_id, Client.is_active == True))
            client = result.scalar_one_or_none()
            if not client:
                raise ValueError("Cliente no encontrado")

        # Validate products and check stock
        items_data = []
        subtotal = Decimal("0")
        tax_amount = Decimal("0")

        for item_data in data.items:
            result = await self.db.execute(select(Product).where(Product.id == item_data.product_id))
            product = result.scalar_one_or_none()

            if not product:
                raise ValueError(f"Producto {item_data.product_id} no encontrado")

            if not product.is_active:
                raise ValueError(f"Producto {product.name} no está activo")

            if product.track_stock and product.stock_quantity < item_data.quantity:
                raise ValueError(f"Stock insuficiente para {product.name}. Disponible: {product.stock_quantity}")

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
        if payments_total < total - Decimal("0.01"):
            raise ValueError(f"El total de pagos ({payments_total}) es menor al total de la venta ({total})")

        # Generate sale number
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        count = await self.db.scalar(
            select(func.count(Sale.id)).where(Sale.sale_number.like(f"V-{today}-%"))
        ) or 0
        sale_number = f"V-{today}-{count + 1:06d}"

        # Create sale
        sale = Sale(
            sale_number=sale_number,
            client_id=data.client_id,
            user_id=user_id,
            subtotal=subtotal,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total=total,
            payment_status=PaymentStatus.PAID if payments_total >= total else PaymentStatus.PARTIAL,
            sale_status=SaleStatus.COMPLETED,
            notes=data.notes,
        )
        self.db.add(sale)
        await self.db.flush()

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
            self.db.add(sale_item)

            # Update stock
            if product.track_stock:
                previous_stock = product.stock_quantity
                product.stock_quantity -= quantity

                movement = StockMovement(
                    product_id=product.id,
                    type=StockMovementType.OUT,
                    quantity=quantity,
                    reference_type="sale",
                    reference_id=sale.id,
                    user_id=user_id,
                    previous_stock=previous_stock,
                    new_stock=product.stock_quantity,
                )
                self.db.add(movement)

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
            self.db.add(payment)

        await self.db.commit()
        await self.db.refresh(sale, attribute_names=["items", "payments", "client"])

        # Generate ticket
        ticket_number = f"T-{sale_number[2:]}"
        ticket = Ticket(
            sale_id=sale.id,
            ticket_number=ticket_number,
            content_json=self._generate_ticket_json(sale),
        )
        self.db.add(ticket)
        await self.db.commit()

        return sale

    def _generate_ticket_json(self, sale: Sale) -> dict:
        return {
            "sale_number": sale.sale_number,
            "date": sale.created_at.isoformat(),
            "client": sale.client.name if sale.client else "Consumidor Final",
            "items": [
                {
                    "name": item.product_name,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price),
                    "discount": float(item.discount),
                    "tax_rate": float(item.tax_rate),
                    "total": float(item.line_total),
                }
                for item in sale.items
            ],
            "subtotal": float(sale.subtotal),
            "tax": float(sale.tax_amount),
            "discount": float(sale.discount_amount),
            "total": float(sale.total),
            "payments": [
                {"method": p.method.value, "amount": float(p.amount)}
                for p in sale.payments
            ],
        }

    async def cancel_sale(self, sale_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(Sale).options(selectinload(Sale.items)).where(Sale.id == sale_id)
        )
        sale = result.scalar_one_or_none()

        if not sale:
            raise ValueError("Venta no encontrada")

        if sale.sale_status == SaleStatus.CANCELLED:
            raise ValueError("La venta ya está cancelada")

        if sale.sale_status == SaleStatus.RETURNED:
            raise ValueError("No se puede cancelar una venta devuelta")

        # Restore stock
        for item in sale.items:
            if item.product_id:
                product_result = await self.db.execute(select(Product).where(Product.id == item.product_id))
                product = product_result.scalar_one_or_none()
                if product and product.track_stock:
                    previous_stock = product.stock_quantity
                    product.stock_quantity += item.quantity

                    movement = StockMovement(
                        product_id=product.id,
                        type=StockMovementType.RETURN,
                        quantity=item.quantity,
                        reference_type="sale_cancel",
                        reference_id=sale.id,
                        user_id=user_id,
                        notes=f"Cancelación de venta {sale.sale_number}",
                        previous_stock=previous_stock,
                        new_stock=product.stock_quantity,
                    )
                    self.db.add(movement)

        sale.sale_status = SaleStatus.CANCELLED
        sale.payment_status = PaymentStatus.REFUNDED
        await self.db.commit()

        return True

    async def create_return(self, data: ReturnCreate, user_id: uuid.UUID) -> Return:
        result = await self.db.execute(
            select(Sale).options(selectinload(Sale.items)).where(Sale.id == data.sale_id)
        )
        sale = result.scalar_one_or_none()

        if not sale:
            raise ValueError("Venta no encontrada")

        if sale.sale_status == SaleStatus.CANCELLED:
            raise ValueError("No se puede devolver una venta cancelada")

        return_items = []
        total_refund = Decimal("0")

        for item_data in data.items:
            sale_item = next((i for i in sale.items if i.id == item_data.sale_item_id), None)
            if not sale_item:
                raise ValueError(f"Item de venta {item_data.sale_item_id} no encontrado")

            if item_data.quantity > sale_item.quantity:
                raise ValueError(f"Cantidad a devolver mayor a la vendida para {sale_item.product_name}")

            # Check if already returned
            existing_returns = await self.db.scalar(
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
                raise ValueError(f"Solo se pueden devolver {available_to_return} unidades de {sale_item.product_name}")

            return_items.append({
                "sale_item": sale_item,
                "quantity": item_data.quantity,
                "refund_amount": item_data.refund_amount,
            })
            total_refund += item_data.refund_amount

        # Create return
        return_obj = Return(
            sale_id=sale.id,
            user_id=user_id,
            reason=data.reason,
            status="pending",
            refund_amount=total_refund,
            notes=data.notes,
        )
        self.db.add(return_obj)
        await self.db.flush()

        for ri in return_items:
            return_item = ReturnItem(
                return_id=return_obj.id,
                sale_item_id=ri["sale_item"].id,
                quantity=ri["quantity"],
                refund_amount=ri["refund_amount"],
            )
            self.db.add(return_item)

        await self.db.commit()
        await self.db.refresh(return_obj, attribute_names=["items", "sale"])

        return return_obj

    async def process_return(self, return_id: uuid.UUID, user_id: uuid.UUID) -> Return:
        result = await self.db.execute(
            select(Return).options(selectinload(Return.items).selectinload(ReturnItem.sale_item)).where(Return.id == return_id)
        )
        return_obj = result.scalar_one_or_none()

        if not return_obj:
            raise ValueError("Devolución no encontrada")

        if return_obj.status == "completed":
            raise ValueError("La devolución ya está completada")

        # Process return - restore stock
        for item in return_obj.items:
            if item.sale_item.product_id:
                product_result = await self.db.execute(select(Product).where(Product.id == item.sale_item.product_id))
                product = product_result.scalar_one_or_none()
                if product and product.track_stock:
                    previous_stock = product.stock_quantity
                    product.stock_quantity += item.quantity

                    movement = StockMovement(
                        product_id=product.id,
                        type=StockMovementType.RETURN,
                        quantity=item.quantity,
                        reference_type="return",
                        reference_id=return_obj.id,
                        user_id=user_id,
                        notes=f"Devolución {return_obj.id}",
                        previous_stock=previous_stock,
                        new_stock=product.stock_quantity,
                    )
                    self.db.add(movement)

        return_obj.status = "completed"
        return_obj.processed_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(return_obj)

        return return_obj