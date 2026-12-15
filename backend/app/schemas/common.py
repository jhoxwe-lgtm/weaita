from typing import Generic, TypeVar, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "use_enum_values": True,
    }


class Message(BaseSchema):
    message: str


class PaginatedResponse(BaseSchema, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


class PaginationParams(BaseSchema):
    page: int = Field(1, ge=1, description="Número de página")
    page_size: int = Field(20, ge=1, le=100, description="Elementos por página")


class DateRangeParams(BaseSchema):
    date_from: Optional[datetime] = Field(None, description="Fecha desde")
    date_to: Optional[datetime] = Field(None, description="Fecha hasta")


class IDModel(BaseSchema):
    id: uuid.UUID


class TimestampModel(BaseSchema):
    created_at: datetime
    updated_at: datetime


class BulkDeleteRequest(BaseSchema):
    ids: List[uuid.UUID] = Field(..., min_length=1, max_length=100)


class BulkActionResponse(BaseSchema):
    success_count: int
    failed_count: int
    failed_ids: List[uuid.UUID] = []