from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime, date
from enum import Enum

from app.schemas.common import BaseSchema


class ReportPeriod(str, Enum):
    TODAY = "today"
    YESTERDAY = "yesterday"
    THIS_WEEK = "this_week"
    LAST_WEEK = "last_week"
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    THIS_YEAR = "this_year"
    CUSTOM = "custom"


class ReportFilters(BaseSchema):
    period: ReportPeriod = ReportPeriod.TODAY
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    user_id: Optional[str] = None
    category_id: Optional[str] = None
    client_id: Optional[str] = None
    payment_method: Optional[str] = None
    group_by: Optional[str] = Field(None, pattern="^(day|week|month|category|product|user|client)$")


class DashboardKPIs(BaseSchema):
    sales_today: Decimal
    sales_this_month: Decimal
    orders_today: int
    orders_this_month: int
    avg_ticket: Decimal
    total_products: int
    low_stock_products: int
    out_of_stock_products: int
    total_clients: int
    new_clients_this_month: int


class SalesReport(BaseSchema):
    period: str
    total_sales: Decimal
    total_orders: int
    avg_ticket: Decimal
    total_tax: Decimal
    total_discount: Decimal
    by_payment_method: List["PaymentMethodSummary"]
    by_category: List["CategorySalesSummary"]
    by_user: List["UserSalesSummary"]
    by_hour: List["HourlySalesSummary"]
    daily_totals: List["DailySalesSummary"]


class PaymentMethodSummary(BaseSchema):
    method: str
    count: int
    total: Decimal
    percentage: Decimal


class CategorySalesSummary(BaseSchema):
    category_id: str
    category_name: str
    count: int
    total: Decimal
    margin: Decimal


class UserSalesSummary(BaseSchema):
    user_id: str
    user_name: str
    count: int
    total: Decimal
    avg_ticket: Decimal


class HourlySalesSummary(BaseSchema):
    hour: int
    count: int
    total: Decimal


class DailySalesSummary(BaseSchema):
    date: date
    count: int
    total: Decimal
    avg_ticket: Decimal


class StockReport(BaseSchema):
    period: str
    total_products: int
    total_value_cost: Decimal
    total_value_sale: Decimal
    potential_profit: Decimal
    low_stock_items: List["LowStockItem"]
    out_of_stock_items: List["OutOfStockItem"]
    top_moving: List["TopMovingItem"]
    stock_by_category: List["CategoryStockSummary"]


class LowStockItem(BaseSchema):
    product_id: str
    sku: str
    name: str
    category: Optional[str] = None
    current_stock: int
    min_stock: int
    unit: str


class OutOfStockItem(BaseSchema):
    product_id: str
    sku: str
    name: str
    category: Optional[str] = None
    unit: str


class TopMovingItem(BaseSchema):
    product_id: str
    sku: str
    name: str
    quantity_sold: int
    total_revenue: Decimal


class CategoryStockSummary(BaseSchema):
    category_id: str
    category_name: str
    product_count: int
    total_stock: int
    total_value: Decimal


class ProfitReport(BaseSchema):
    period: str
    gross_revenue: Decimal
    cost_of_goods_sold: Decimal
    gross_profit: Decimal
    gross_margin_percent: Decimal
    total_tax: Decimal
    total_discount: Decimal
    net_profit: Decimal
    by_category: List["CategoryProfitSummary"]
    by_product: List["ProductProfitSummary"]


class CategoryProfitSummary(BaseSchema):
    category_id: str
    category_name: str
    revenue: Decimal
    cost: Decimal
    profit: Decimal
    margin_percent: Decimal


class ProductProfitSummary(BaseSchema):
    product_id: str
    sku: str
    name: str
    quantity_sold: int
    revenue: Decimal
    cost: Decimal
    profit: Decimal
    margin_percent: Decimal


class CustomReportRequest(BaseSchema):
    report_type: str = Field(..., pattern="^(sales|stock|profit|custom)$")
    filters: ReportFilters
    columns: List[str] = []
    group_by: Optional[str] = None
    sort_by: Optional[str] = None
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")


SalesReport.model_rebuild()
StockReport.model_rebuild()
ProfitReport.model_rebuild()