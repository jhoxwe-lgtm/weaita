from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from decimal import Decimal
from datetime import datetime, date
import uuid

from app.schemas.common import BaseSchema, PaginationParams


class ClientCreate(BaseSchema):
    document_type: Optional[str] = Field(None, max_length=20)
    document_number: Optional[str] = Field(None, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = Field(default="Argentina", max_length=100)
    tax_condition: Optional[str] = Field(None, max_length=50)
    credit_limit: Decimal = Field(default=0, ge=0, decimal_places=2)
    notes: Optional[str] = None


class ClientUpdate(BaseSchema):
    document_type: Optional[str] = Field(None, max_length=20)
    document_number: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: Optional[str] = Field(None, max_length=100)
    tax_condition: Optional[str] = Field(None, max_length=50)
    credit_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class ClientResponse(BaseSchema):
    id: uuid.UUID
    document_type: Optional[str] = None
    document_number: Optional[str] = None
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: str
    tax_condition: Optional[str] = None
    credit_limit: Decimal
    current_balance: Decimal
    is_active: bool
    notes: Optional[str] = None
    sale_count: int = 0
    total_spent: Decimal = 0
    created_at: datetime
    updated_at: datetime


class SaleItemCreate(BaseSchema):
    product_id: uuid.UUID
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0, decimal_places=4)
    discount: Decimal = Field(default=0, ge=0, decimal_places=4)
    tax_rate: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)


class SaleItemResponse(BaseSchema):
    id: uuid.UUID
    product_id: Optional[uuid.UUID] = None
    product_name: str
    product_sku: Optional[str] = None
    unit_price: Decimal
    quantity: int
    discount: Decimal
    tax_rate: Decimal
    line_total: Decimal


class PaymentCreate(BaseSchema):
    method: str = Field(..., pattern="^(cash|card|transfer|check|mixed|other)$")
    amount: Decimal = Field(..., gt=0, decimal_places=4)
    reference: Optional[str] = Field(None, max_length=100)
    received_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=4)


class PaymentResponse(BaseSchema):
    id: uuid.UUID
    method: str
    amount: Decimal
    reference: Optional[str] = None
    received_amount: Optional[Decimal] = None
    change_amount: Optional[Decimal] = None
    status: str
    processed_at: datetime


class SaleCreate(BaseSchema):
    client_id: Optional[uuid.UUID] = None
    items: List[SaleItemCreate] = Field(..., min_length=1)
    payments: List[PaymentCreate] = Field(..., min_length=1)
    discount_amount: Decimal = Field(default=0, ge=0, decimal_places=4)
    notes: Optional[str] = None


class SaleUpdate(BaseSchema):
    client_id: Optional[uuid.UUID] = None
    discount_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    notes: Optional[str] = None
    sale_status: Optional[str] = Field(None, pattern="^(completed|cancelled|returned|pending)$")


class SaleResponse(BaseSchema):
    id: uuid.UUID
    sale_number: str
    client_id: Optional[uuid.UUID] = None
    client: Optional[ClientResponse] = None
    user_id: uuid.UUID
    user_name: Optional[str] = None
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total: Decimal
    payment_status: str
    sale_status: str
    notes: Optional[str] = None
    items: List[SaleItemResponse] = []
    payments: List[PaymentResponse] = []
    created_at: datetime
    updated_at: datetime


class SaleListParams(PaginationParams):
    search: Optional[str] = None
    client_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    payment_status: Optional[str] = None
    sale_status: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    min_total: Optional[Decimal] = None
    max_total: Optional[Decimal] = None


class ReturnItemCreate(BaseSchema):
    sale_item_id: uuid.UUID
    quantity: int = Field(..., gt=0)
    refund_amount: Decimal = Field(..., ge=0, decimal_places=4)


class ReturnCreate(BaseSchema):
    sale_id: uuid.UUID
    items: List[ReturnItemCreate] = Field(..., min_length=1)
    reason: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None


class ReturnUpdate(BaseSchema):
    status: Optional[str] = Field(None, pattern="^(pending|approved|rejected|completed)$")
    notes: Optional[str] = None


class ReturnItemResponse(BaseSchema):
    id: uuid.UUID
    sale_item_id: uuid.UUID
    product_name: str
    quantity: int
    refund_amount: Decimal


class ReturnResponse(BaseSchema):
    id: uuid.UUID
    sale_id: uuid.UUID
    sale_number: str
    user_id: uuid.UUID
    user_name: Optional[str] = None
    reason: Optional[str] = None
    status: str
    refund_amount: Decimal
    notes: Optional[str] = None
    items: List[ReturnItemResponse] = []
    created_at: datetime
    processed_at: Optional[datetime] = None


class TicketResponse(BaseSchema):
    id: uuid.UUID
    sale_id: uuid.UUID
    ticket_number: str
    content_json: Optional[dict] = None
    printed_at: Optional[datetime] = None
    printer_name: Optional[str] = None
    reprint_count: int


class PosProductSearch(BaseSchema):
    query: str = Field(..., min_length=1)
    limit: int = Field(default=10, ge=1, le=50)


class PosProductResult(BaseSchema):
    id: uuid.UUID
    sku: str
    barcode: Optional[str] = None
    name: str
    sale_price: Decimal
    tax_rate: Decimal
    stock_quantity: int
    track_stock: bool
    image_url: Optional[str] = None