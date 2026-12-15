import uuid
from datetime import datetime, timezone
from typing import List, Optional
from decimal import Decimal
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, Integer, Numeric, Index, Enum as SQLEnum, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
import enum

from app.models.base import Base, BaseModel


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    CARD = "card"
    TRANSFER = "transfer"
    CHECK = "check"
    MIXED = "mixed"
    OTHER = "other"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    PARTIAL = "partial"
    REFUNDED = "refunded"
    FAILED = "failed"


class SaleStatus(str, enum.Enum):
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RETURNED = "returned"
    PENDING = "pending"


class Client(BaseModel):
    __tablename__ = "clients"

    document_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    document_number: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    country: Mapped[str] = mapped_column(String(100), default="Argentina", nullable=False)
    tax_condition: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    credit_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    current_balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    sales: Mapped[List["Sale"]] = relationship("Sale", back_populates="client", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Client(id={self.id}, name={self.name}, doc={self.document_number})>"


class Sale(BaseModel):
    __tablename__ = "sales"

    sale_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    client_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=0)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=0)
    payment_status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus, native_enum=False), default=PaymentStatus.PENDING, nullable=False, index=True
    )
    sale_status: Mapped[SaleStatus] = mapped_column(
        SQLEnum(SaleStatus, native_enum=False), default=SaleStatus.COMPLETED, nullable=False, index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extra_data: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, nullable=True)

    # Relationships
    client: Mapped[Optional[Client]] = relationship("Client", back_populates="sales", lazy="selectin")
    user: Mapped["User"] = relationship("User", back_populates="sales", lazy="selectin")
    items: Mapped[List["SaleItem"]] = relationship(
        "SaleItem", back_populates="sale", cascade="all, delete-orphan", lazy="selectin"
    )
    payments: Mapped[List["Payment"]] = relationship(
        "Payment", back_populates="sale", cascade="all, delete-orphan", lazy="selectin"
    )
    ticket: Mapped[Optional["Ticket"]] = relationship(
        "Ticket", back_populates="sale", cascade="all, delete-orphan", lazy="selectin", uselist=False
    )
    returns: Mapped[List["Return"]] = relationship("Return", back_populates="sale", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Sale(id={self.id}, number={self.sale_number}, total={self.total})>"


class SaleItem(BaseModel):
    __tablename__ = "sale_items"

    sale_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sales.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_sku: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    cost_price: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=0)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)

    sale: Mapped[Sale] = relationship("Sale", back_populates="items", lazy="selectin")
    product: Mapped[Optional["Product"]] = relationship("Product", back_populates="sale_items", lazy="selectin")
    return_items: Mapped[List["ReturnItem"]] = relationship("ReturnItem", back_populates="sale_item", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<SaleItem(id={self.id}, product={self.product_name}, qty={self.quantity})>"


class Payment(BaseModel):
    __tablename__ = "payments"

    sale_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sales.id", ondelete="CASCADE"), nullable=False, index=True
    )
    method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod, native_enum=False), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    received_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    change_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    sale: Mapped[Sale] = relationship("Sale", back_populates="payments", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Payment(id={self.id}, sale_id={self.sale_id}, method={self.method}, amount={self.amount})>"


class Ticket(BaseModel):
    __tablename__ = "tickets"

    sale_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sales.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    ticket_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    content_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    printed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    printer_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    reprint_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    sale: Mapped[Sale] = relationship("Sale", back_populates="ticket", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Ticket(id={self.id}, number={self.ticket_number})>"


class Return(BaseModel):
    __tablename__ = "returns"

    sale_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sales.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    sale: Mapped[Sale] = relationship("Sale", back_populates="returns", lazy="selectin")
    user: Mapped["User"] = relationship("User", back_populates="returns", lazy="selectin")
    items: Mapped[List["ReturnItem"]] = relationship(
        "ReturnItem", back_populates="return_", cascade="all, delete-orphan", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Return(id={self.id}, sale_id={self.sale_id}, status={self.status})>"


class ReturnItem(BaseModel):
    __tablename__ = "return_items"

    return_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("returns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sale_item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sale_items.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)

    return_: Mapped[Return] = relationship("Return", back_populates="items", lazy="selectin")
    sale_item: Mapped[SaleItem] = relationship("SaleItem", back_populates="return_items", lazy="selectin")

    def __repr__(self) -> str:
        return f"<ReturnItem(id={self.id}, return_id={self.return_id}, qty={self.quantity})>"


# Indexes
Index("ix_sale_number_status", Sale.sale_number, Sale.sale_status)
Index("ix_sale_client_date", Sale.client_id, Sale.created_at)
Index("ix_sale_user_date", Sale.user_id, Sale.created_at)
Index("ix_payment_sale_method", Payment.sale_id, Payment.method)
Index("ix_return_sale_status", Return.sale_id, Return.status)