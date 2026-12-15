from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime
import uuid

from app.schemas.common import BaseSchema, PaginationParams


class CategoryCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    parent_id: Optional[uuid.UUID] = None
    is_active: bool = True
    sort_order: int = 0
    image_url: Optional[str] = Field(None, max_length=500)


class CategoryUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    parent_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None
    image_url: Optional[str] = Field(None, max_length=500)


class CategoryResponse(BaseSchema):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    parent_id: Optional[uuid.UUID] = None
    is_active: bool
    sort_order: int
    image_url: Optional[str] = None
    children: List["CategoryResponse"] = []
    product_count: int = 0
    created_at: datetime
    updated_at: datetime


class ProductImageCreate(BaseSchema):
    url: str = Field(..., max_length=500)
    alt_text: Optional[str] = Field(None, max_length=255)
    is_primary: bool = False
    sort_order: int = 0


class ProductImageResponse(BaseSchema):
    id: uuid.UUID
    product_id: uuid.UUID
    url: str
    alt_text: Optional[str] = None
    is_primary: bool
    sort_order: int
    created_at: datetime


class ProductCreate(BaseSchema):
    sku: str = Field(..., min_length=1, max_length=100)
    barcode: Optional[str] = Field(None, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    cost_price: Decimal = Field(..., ge=0, decimal_places=4)
    sale_price: Decimal = Field(..., ge=0, decimal_places=4)
    tax_rate: Decimal = Field(default=Decimal("21.00"), ge=0, le=100, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=0, ge=0)
    max_stock_level: Optional[int] = Field(None, ge=0)
    unit: str = Field(default="unidad", max_length=50)
    track_stock: bool = True
    is_active: bool = True
    image_url: Optional[str] = Field(None, max_length=500)
    attributes: Optional[dict] = None
    images: List[ProductImageCreate] = []


class ProductUpdate(BaseSchema):
    sku: Optional[str] = Field(None, min_length=1, max_length=100)
    barcode: Optional[str] = Field(None, max_length=100)
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    cost_price: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    sale_price: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    stock_quantity: Optional[int] = Field(None, ge=0)
    min_stock_level: Optional[int] = Field(None, ge=0)
    max_stock_level: Optional[int] = Field(None, ge=0)
    unit: Optional[str] = Field(None, max_length=50)
    track_stock: Optional[bool] = None
    is_active: Optional[bool] = None
    image_url: Optional[str] = Field(None, max_length=500)
    attributes: Optional[dict] = None


class ProductResponse(BaseSchema):
    id: uuid.UUID
    sku: str
    barcode: Optional[str] = None
    name: str
    description: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    category: Optional[CategoryResponse] = None
    cost_price: Decimal
    sale_price: Decimal
    tax_rate: Decimal
    stock_quantity: int
    min_stock_level: int
    max_stock_level: Optional[int] = None
    unit: str
    track_stock: bool
    is_active: bool
    image_url: Optional[str] = None
    attributes: Optional[dict] = None
    images: List[ProductImageResponse] = []
    is_low_stock: bool = False
    is_out_of_stock: bool = False
    created_at: datetime
    updated_at: datetime


class ProductListParams(PaginationParams):
    search: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None
    track_stock: Optional[bool] = None
    low_stock: Optional[bool] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None


class StockMovementCreate(BaseSchema):
    product_id: uuid.UUID
    type: str = Field(..., pattern="^(IN|OUT|ADJUSTMENT|TRANSFER|RETURN|INITIAL)$")
    quantity: int = Field(..., gt=0)
    reference_type: Optional[str] = Field(None, max_length=50)
    reference_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class StockMovementResponse(BaseSchema):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    product_sku: str
    type: str
    quantity: int
    reference_type: Optional[str] = None
    reference_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    user_name: Optional[str] = None
    notes: Optional[str] = None
    previous_stock: int
    new_stock: int
    created_at: datetime


class StockMovementListParams(PaginationParams):
    product_id: Optional[uuid.UUID] = None
    type: Optional[str] = None
    reference_type: Optional[str] = None
    user_id: Optional[uuid.UUID] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class StockAdjustmentRequest(BaseSchema):
    product_id: uuid.UUID
    new_quantity: int = Field(..., ge=0)
    reason: str = Field(..., min_length=1, max_length=255)


class BulkStockUpdate(BaseSchema):
    updates: List[StockAdjustmentRequest] = Field(..., min_length=1, max_length=100)