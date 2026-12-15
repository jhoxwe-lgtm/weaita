import uuid
from datetime import datetime, timezone, date
from typing import List, Optional
from decimal import Decimal
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, Integer, Numeric, Index, Enum as SQLEnum, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
import enum

from app.models.base import Base, BaseModel


class PurchaseOrderStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    CONFIRMED = "confirmed"
    PARTIAL = "partial"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class Supplier(BaseModel):
    __tablename__ = "suppliers"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tax_id: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True, index=True)
    payment_terms: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    purchase_orders: Mapped[List["PurchaseOrder"]] = relationship(
        "PurchaseOrder", back_populates="supplier", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<Supplier(id={self.id}, name={self.name})>"


class PurchaseOrder(BaseModel):
    __tablename__ = "purchase_orders"

    order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[PurchaseOrderStatus] = mapped_column(
        SQLEnum(PurchaseOrderStatus, native_enum=False), default=PurchaseOrderStatus.DRAFT, nullable=False, index=True
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    expected_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extra_data: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, nullable=True)

    supplier: Mapped[Supplier] = relationship("Supplier", back_populates="purchase_orders", lazy="selectin")
    user: Mapped["User"] = relationship("User", back_populates="purchase_orders", lazy="selectin")
    items: Mapped[List["PurchaseOrderItem"]] = relationship(
        "PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan", lazy="selectin"
    )
    receipts: Mapped[List["PurchaseReceipt"]] = relationship(
        "PurchaseReceipt", back_populates="purchase_order", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<PurchaseOrder(id={self.id}, number={self.order_number}, status={self.status})>"


class PurchaseOrderItem(BaseModel):
    __tablename__ = "purchase_order_items"

    purchase_order_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    quantity_ordered: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)

    purchase_order: Mapped[PurchaseOrder] = relationship("PurchaseOrder", back_populates="items", lazy="selectin")
    product: Mapped[Optional["Product"]] = relationship("Product", back_populates="purchase_items", lazy="selectin")
    receipt_items: Mapped[List["PurchaseReceiptItem"]] = relationship(
        "PurchaseReceiptItem", back_populates="purchase_order_item", lazy="dynamic"
    )

    @property
    def quantity_pending(self) -> int:
        return self.quantity_ordered - self.quantity_received

    @property
    def is_fully_received(self) -> bool:
        return self.quantity_received >= self.quantity_ordered

    def __repr__(self) -> str:
        return f"<PurchaseOrderItem(id={self.id}, product={self.product_name}, ordered={self.quantity_ordered}, received={self.quantity_received})>"


class PurchaseReceipt(BaseModel):
    __tablename__ = "purchase_receipts"

    purchase_order_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("purchase_orders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    receipt_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    received_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    purchase_order: Mapped[PurchaseOrder] = relationship("PurchaseOrder", back_populates="receipts", lazy="selectin")
    user: Mapped["User"] = relationship("User", back_populates="purchase_receipts", lazy="selectin")
    items: Mapped[List["PurchaseReceiptItem"]] = relationship(
        "PurchaseReceiptItem", back_populates="purchase_receipt", cascade="all, delete-orphan", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<PurchaseReceipt(id={self.id}, number={self.receipt_number})>"


class PurchaseReceiptItem(BaseModel):
    __tablename__ = "purchase_receipt_items"

    purchase_receipt_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("purchase_receipts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purchase_order_item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("purchase_order_items.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    quantity_received: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)

    purchase_receipt: Mapped[PurchaseReceipt] = relationship(
        "PurchaseReceipt", back_populates="items", lazy="selectin"
    )
    purchase_order_item: Mapped[PurchaseOrderItem] = relationship(
        "PurchaseOrderItem", back_populates="receipt_items", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<PurchaseReceiptItem(id={self.id}, qty={self.quantity_received}, cost={self.unit_cost})>"


# Indexes
Index("ix_purchase_order_supplier_status", PurchaseOrder.supplier_id, PurchaseOrder.status)
Index("ix_purchase_order_user_date", PurchaseOrder.user_id, PurchaseOrder.created_at)
Index("ix_purchase_receipt_order_date", PurchaseReceipt.purchase_order_id, PurchaseReceipt.received_date)