import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Text, Boolean, DateTime, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from app.models.base import Base, BaseModel


class CompanySettings(BaseModel):
    __tablename__ = "company_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    trade_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    tax_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    default_tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("21.00"), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="ARS", nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="America/Argentina/Buenos_Aires", nullable=False)
    invoice_prefix: Mapped[str] = mapped_column(String(20), default="V", nullable=False)
    purchase_prefix: Mapped[str] = mapped_column(String(20), default="OC", nullable=False)

    def __repr__(self) -> str:
        return f"<CompanySettings(name={self.name})>"


class TaxConfig(BaseModel):
    __tablename__ = "tax_configs"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return f"<TaxConfig(name={self.name}, rate={self.rate}%)>"


class PosConfig(BaseModel):
    __tablename__ = "pos_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    auto_print_ticket: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    default_payment_method: Mapped[str] = mapped_column(String(20), default="cash", nullable=False)
    allow_discount: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("100"), nullable=False)
    require_client: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quick_products_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quick_products: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)

    def __repr__(self) -> str:
        return f"<PosConfig(auto_print={self.auto_print_ticket})>"


class PrinterConfig(BaseModel):
    __tablename__ = "printer_configs"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    connection_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    port: Mapped[Optional[int]] = mapped_column(nullable=True)
    paper_width: Mapped[int] = mapped_column(default=80, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    settings: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    def __repr__(self) -> str:
        return f"<PrinterConfig(name={self.name}, type={self.type})>"