from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
import uuid

from app.schemas.common import BaseSchema


class CompanySettingsUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    trade_name: Optional[str] = Field(None, max_length=255)
    tax_id: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=255)
    logo_url: Optional[str] = Field(None, max_length=500)
    default_tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    currency: Optional[str] = Field(None, max_length=3)
    timezone: Optional[str] = Field(None, max_length=50)
    invoice_prefix: Optional[str] = Field(None, max_length=20)
    purchase_prefix: Optional[str] = Field(None, max_length=20)


class CompanySettingsResponse(BaseSchema):
    id: uuid.UUID
    name: str
    trade_name: Optional[str] = None
    tax_id: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None
    default_tax_rate: Decimal
    currency: str
    timezone: str
    invoice_prefix: str
    purchase_prefix: str
    updated_at: datetime


class TaxConfigCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    rate: Decimal = Field(..., ge=0, le=100, decimal_places=2)
    description: Optional[str] = None
    is_default: bool = False
    is_active: bool = True


class TaxConfigUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    rate: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    description: Optional[str] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None


class TaxConfigResponse(BaseSchema):
    id: uuid.UUID
    name: str
    rate: Decimal
    description: Optional[str] = None
    is_default: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PosConfigUpdate(BaseSchema):
    auto_print_ticket: Optional[bool] = None
    default_payment_method: Optional[str] = Field(None, pattern="^(cash|card|transfer|check|mixed|other)$")
    allow_discount: Optional[bool] = None
    max_discount_percent: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    require_client: Optional[bool] = None
    quick_products_enabled: Optional[bool] = None
    quick_products: Optional[List[uuid.UUID]] = None


class PosConfigResponse(BaseSchema):
    id: uuid.UUID
    auto_print_ticket: bool
    default_payment_method: str
    allow_discount: bool
    max_discount_percent: Decimal
    require_client: bool
    quick_products_enabled: bool
    quick_products: List[uuid.UUID] = Field(default_factory=list)
    updated_at: datetime

    @field_validator("quick_products", mode="before")
    @classmethod
    def normalize_quick_products(cls, value):
        return value or []


class PrinterConfigCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., pattern="^(thermal|a4|pdf)$")
    connection_type: Optional[str] = Field(None, pattern="^(usb|network|bluetooth)$")
    ip_address: Optional[str] = Field(None, max_length=50)
    port: Optional[int] = Field(None, ge=1, le=65535)
    paper_width: int = Field(default=80, ge=58, le=216)
    is_default: bool = False
    is_active: bool = True
    settings: Optional[dict] = None


class PrinterConfigUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[str] = Field(None, pattern="^(thermal|a4|pdf)$")
    connection_type: Optional[str] = Field(None, pattern="^(usb|network|bluetooth)$")
    ip_address: Optional[str] = Field(None, max_length=50)
    port: Optional[int] = Field(None, ge=1, le=65535)
    paper_width: Optional[int] = Field(None, ge=58, le=216)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    settings: Optional[dict] = None


class PrinterConfigResponse(BaseSchema):
    id: uuid.UUID
    name: str
    type: str
    connection_type: Optional[str] = None
    ip_address: Optional[str] = None
    port: Optional[int] = None
    paper_width: int
    is_default: bool
    is_active: bool
    settings: Optional[dict] = None
    created_at: datetime
    updated_at: datetime