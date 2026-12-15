from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from decimal import Decimal
from datetime import datetime, date
import uuid

from app.schemas.common import BaseSchema, PaginationParams


class SupplierCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=255)
    contact_person: Optional[str] = Field(None, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    tax_id: Optional[str] = Field(None, max_length=50)
    payment_terms: Optional[str] = Field(None, max_length=100)
    is_active: bool = True
    notes: Optional[str] = None


class SupplierUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    contact_person: Optional[str] = Field(None, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    tax_id: Optional[str] = Field(None, max_length=50)
    payment_terms: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class SupplierResponse(BaseSchema):
    id: uuid.UUID
    name: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    tax_id: Optional[str] = None
    payment_terms: Optional[str] = None
    is_active: bool
    notes: Optional[str] = None
    order_count: int = 0
    total_purchased: Decimal = 0
    created_at: datetime
    updated_at: datetime


class SupplierListParams(PaginationParams):
    search: Optional[str] = None
    is_active: Optional[bool] = None


class PurchaseOrderItemCreate(BaseSchema):
    product_id: Optional[uuid.UUID] = None
    product_name: str = Field(..., min_length=1, max_length=255)
    unit_cost: Decimal = Field(..., ge=0, decimal_places=4)
    quantity_ordered: int = Field(..., gt=0)
    tax_rate: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)


class PurchaseOrderItemUpdate(BaseSchema):
    product_id: Optional[uuid.UUID] = None
    product_name: Optional[str] = Field(None, min_length=1, max_length=255)
    unit_cost: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    quantity_ordered: Optional[int] = Field(None, gt=0)
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)


class PurchaseOrderItemResponse(BaseSchema):
    id: uuid.UUID
    product_id: Optional[uuid.UUID] = None
    product_name: str
    unit_cost: Decimal
    quantity_ordered: int
    quantity_received: int
    tax_rate: Decimal
    line_total: Decimal
    quantity_pending: int
    is_fully_received: bool


class PurchaseOrderCreate(BaseSchema):
    supplier_id: uuid.UUID
    items: List[PurchaseOrderItemCreate] = Field(..., min_length=1)
    expected_date: Optional[date] = None
    notes: Optional[str] = None


class PurchaseOrderUpdate(BaseSchema):
    supplier_id: Optional[uuid.UUID] = None
    items: Optional[List[PurchaseOrderItemUpdate]] = None
    expected_date: Optional[date] = None
    notes: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(draft|sent|confirmed|partial|received|cancelled)$")


class PurchaseOrderResponse(BaseSchema):
    id: uuid.UUID
    order_number: str
    supplier_id: uuid.UUID
    supplier: Optional[SupplierResponse] = None
    user_id: uuid.UUID
    user_name: Optional[str] = None
    status: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    expected_date: Optional[date] = None
    notes: Optional[str] = None
    items: List[PurchaseOrderItemResponse] = []
    created_at: datetime
    updated_at: datetime


class PurchaseOrderListParams(PaginationParams):
    search: Optional[str] = None
    supplier_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    status: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None


class ReceiveItemsRequest(BaseSchema):
    items: List["ReceiveItemRequest"] = Field(..., min_length=1)
    notes: Optional[str] = None


class ReceiveItemRequest(BaseSchema):
    purchase_order_item_id: uuid.UUID
    quantity_received: int = Field(..., gt=0)
    unit_cost: Decimal = Field(..., ge=0, decimal_places=4)


class PurchaseReceiptItemResponse(BaseSchema):
    id: uuid.UUID
    purchase_order_item_id: uuid.UUID
    product_name: str
    quantity_received: int
    unit_cost: Decimal


class PurchaseReceiptResponse(BaseSchema):
    id: uuid.UUID
    purchase_order_id: uuid.UUID
    purchase_order_number: str
    user_id: uuid.UUID
    user_name: Optional[str] = None
    receipt_number: str
    received_date: datetime
    notes: Optional[str] = None
    items: List[PurchaseReceiptItemResponse] = []


class PurchaseReceiptListParams(PaginationParams):
    purchase_order_id: Optional[uuid.UUID] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None


ReceiveItemsRequest.model_rebuild()