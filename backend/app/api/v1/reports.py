from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, case
from sqlalchemy.orm import selectinload
from typing import List, Optional
from decimal import Decimal
from datetime import datetime, date, timedelta, timezone

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission
from app.models.sale import Sale, SaleItem, Payment, PaymentMethod, PaymentStatus, SaleStatus, Client
from app.models.product import Product, Category
from app.models.purchase import PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus
from app.models.user import User
from app.schemas.report import (
    ReportPeriod,
    ReportFilters,
    DashboardKPIs,
    SalesReport,
    StockReport,
    ProfitReport,
    PaymentMethodSummary,
    CategorySalesSummary,
    UserSalesSummary,
    HourlySalesSummary,
    DailySalesSummary,
    LowStockItem,
    OutOfStockItem,
    TopMovingItem,
    CategoryStockSummary,
    CategoryProfitSummary,
    ProductProfitSummary,
)
from app.schemas.common import Message

router = APIRouter()


def get_period_value(period: ReportPeriod | str) -> str:
    return period.value if isinstance(period, ReportPeriod) else str(period)


def get_date_range(period: ReportPeriod, date_from: Optional[date], date_to: Optional[date]) -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

    if period == ReportPeriod.TODAY:
        return today_start, today_start + timedelta(days=1)
    elif period == ReportPeriod.YESTERDAY:
        yesterday = today_start - timedelta(days=1)
        return yesterday, today_start
    elif period == ReportPeriod.THIS_WEEK:
        week_start = today_start - timedelta(days=now.weekday())
        return week_start, week_start + timedelta(days=7)
    elif period == ReportPeriod.LAST_WEEK:
        this_week_start = today_start - timedelta(days=now.weekday())
        last_week_start = this_week_start - timedelta(days=7)
        return last_week_start, this_week_start
    elif period == ReportPeriod.THIS_MONTH:
        month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        next_month = month_start + timedelta(days=32)
        month_end = datetime(next_month.year, next_month.month, 1, tzinfo=timezone.utc)
        return month_start, month_end
    elif period == ReportPeriod.LAST_MONTH:
        this_month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        last_month_end = this_month_start
        last_month_start = (last_month_end - timedelta(days=1)).replace(day=1)
        return last_month_start, last_month_end
    elif period == ReportPeriod.THIS_YEAR:
        year_start = datetime(now.year, 1, 1, tzinfo=timezone.utc)
        next_year = year_start + timedelta(days=366)
        year_end = datetime(next_year.year, 1, 1, tzinfo=timezone.utc)
        return year_start, year_end
    elif period == ReportPeriod.CUSTOM:
        if not date_from or not date_to:
            raise ValueError("Para período personalizado se requieren date_from y date_to")
        return (
            datetime.combine(date_from, datetime.min.time(), tzinfo=timezone.utc),
            datetime.combine(date_to, datetime.max.time(), tzinfo=timezone.utc),
        )
    else:
        return today_start, today_start + timedelta(days=1)


@router.get("/dashboard", response_model=DashboardKPIs)
async def get_dashboard_kpis(
    current_user: User = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

    # Sales today
    sales_today = await db.scalar(
        select(func.coalesce(func.sum(Sale.total), Decimal("0")))
        .where(Sale.created_at >= today_start, Sale.sale_status == SaleStatus.COMPLETED)
    ) or Decimal("0")

    # Sales this month
    sales_this_month = await db.scalar(
        select(func.coalesce(func.sum(Sale.total), Decimal("0")))
        .where(Sale.created_at >= month_start, Sale.sale_status == SaleStatus.COMPLETED)
    ) or Decimal("0")

    # Orders today
    orders_today = await db.scalar(
        select(func.count(Sale.id))
        .where(Sale.created_at >= today_start, Sale.sale_status == SaleStatus.COMPLETED)
    ) or 0

    # Orders this month
    orders_this_month = await db.scalar(
        select(func.count(Sale.id))
        .where(Sale.created_at >= month_start, Sale.sale_status == SaleStatus.COMPLETED)
    ) or 0

    # Average ticket
    avg_ticket = sales_this_month / orders_this_month if orders_this_month > 0 else Decimal("0")

    # Products
    total_products = await db.scalar(select(func.count(Product.id)).where(Product.is_active == True)) or 0
    low_stock_products = await db.scalar(
        select(func.count(Product.id))
        .where(Product.is_active == True, Product.track_stock == True, Product.stock_quantity <= Product.min_stock_level)
    ) or 0
    out_of_stock_products = await db.scalar(
        select(func.count(Product.id))
        .where(Product.is_active == True, Product.track_stock == True, Product.stock_quantity <= 0)
    ) or 0

    # Clients
    total_clients = await db.scalar(select(func.count(Client.id))) or 0
    new_clients_this_month = await db.scalar(
        select(func.count(Client.id))
        .where(Client.created_at >= month_start)
    ) or 0

    return DashboardKPIs(
        sales_today=sales_today,
        sales_this_month=sales_this_month,
        orders_today=orders_today,
        orders_this_month=orders_this_month,
        avg_ticket=avg_ticket,
        total_products=total_products,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products,
        total_clients=total_clients,
        new_clients_this_month=new_clients_this_month,
    )


@router.get("/sales", response_model=SalesReport)
async def get_sales_report(
    filters: ReportFilters = Depends(),
    current_user: User = Depends(require_permission("reports:sales")),
    db: AsyncSession = Depends(get_db),
):
    date_from, date_to = get_date_range(filters.period, filters.date_from, filters.date_to)

    # Base query for completed sales
    base_query = select(Sale).where(
        Sale.created_at >= date_from,
        Sale.created_at <= date_to,
        Sale.sale_status == SaleStatus.COMPLETED,
    )

    if filters.user_id:
        base_query = base_query.where(Sale.user_id == filters.user_id)
    if filters.client_id:
        base_query = base_query.where(Sale.client_id == filters.client_id)
    if filters.payment_method:
        base_query = base_query.join(Payment).where(Payment.method == filters.payment_method)

    # Totals
    total_sales = await db.scalar(
        select(func.coalesce(func.sum(Sale.total), Decimal("0"))).select_from(base_query.subquery())
    ) or Decimal("0")
    total_orders = await db.scalar(
        select(func.count(Sale.id)).select_from(base_query.subquery())
    ) or 0
    total_tax = await db.scalar(
        select(func.coalesce(func.sum(Sale.tax_amount), Decimal("0"))).select_from(base_query.subquery())
    ) or Decimal("0")
    total_discount = await db.scalar(
        select(func.coalesce(func.sum(Sale.discount_amount), Decimal("0"))).select_from(base_query.subquery())
    ) or Decimal("0")
    avg_ticket = total_sales / total_orders if total_orders > 0 else Decimal("0")

    # By payment method
    payment_methods = await db.execute(
        select(
            Payment.method,
            func.count(Payment.id).label("count"),
            func.coalesce(func.sum(Payment.amount), Decimal("0")).label("total"),
        )
        .join(Sale)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Payment.method)
    )
    by_payment_method = [
        PaymentMethodSummary(
            method=row.method,
            count=row.count,
            total=row.total,
            percentage=(row.total / total_sales * 100) if total_sales > 0 else Decimal("0"),
        )
        for row in payment_methods
    ]

    # By category
    category_sales = await db.execute(
        select(
            Category.id,
            Category.name,
            func.count(SaleItem.id).label("count"),
            func.coalesce(func.sum(SaleItem.line_total), Decimal("0")).label("total"),
        )
        .select_from(Product)
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .join(Category, Product.category_id == Category.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Category.id, Category.name)
    )
    by_category = []
    for row in category_sales:
        revenue = row.total
        cost = await db.scalar(
            select(func.coalesce(func.sum(Product.cost_price * SaleItem.quantity), Decimal("0")))
            .select_from(Product)
            .join(SaleItem, SaleItem.product_id == Product.id)
            .join(Sale, SaleItem.sale_id == Sale.id)
            .where(
                Sale.created_at >= date_from,
                Sale.created_at <= date_to,
                Sale.sale_status == SaleStatus.COMPLETED,
                Product.category_id == row.id,
            )
        ) or Decimal("0")
        margin = ((revenue - cost) / revenue * 100) if revenue > 0 else Decimal("0")
        by_category.append(CategorySalesSummary(
            category_id=str(row.id),
            category_name=row.name,
            count=row.count,
            total=revenue,
            margin=margin,
        ))

    # By user
    user_sales = await db.execute(
        select(
            User.id,
            User.full_name,
            func.count(Sale.id).label("count"),
            func.coalesce(func.sum(Sale.total), Decimal("0")).label("total"),
        )
        .join(Sale, Sale.user_id == User.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(User.id, User.full_name)
    )
    by_user = [
        UserSalesSummary(
            user_id=str(row.id),
            user_name=row.full_name,
            count=row.count,
            total=row.total,
            avg_ticket=row.total / row.count if row.count > 0 else Decimal("0"),
        )
        for row in user_sales
    ]

    # By hour
    hourly_sales = await db.execute(
        select(
            func.extract("hour", Sale.created_at).label("hour"),
            func.count(Sale.id).label("count"),
            func.coalesce(func.sum(Sale.total), Decimal("0")).label("total"),
        )
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(func.extract("hour", Sale.created_at))
        .order_by(func.extract("hour", Sale.created_at))
    )
    by_hour = [
        HourlySalesSummary(
            hour=int(row.hour),
            count=row.count,
            total=row.total,
        )
        for row in hourly_sales
    ]

    # Daily totals
    daily_sales = await db.execute(
        select(
            func.date(Sale.created_at).label("date"),
            func.count(Sale.id).label("count"),
            func.coalesce(func.sum(Sale.total), Decimal("0")).label("total"),
        )
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(func.date(Sale.created_at))
        .order_by(func.date(Sale.created_at))
    )
    daily_totals = [
        DailySalesSummary(
            date=row.date,
            count=row.count,
            total=row.total,
            avg_ticket=row.total / row.count if row.count > 0 else Decimal("0"),
        )
        for row in daily_sales
    ]

    return SalesReport(
        period=get_period_value(filters.period),
        total_sales=total_sales,
        total_orders=total_orders,
        avg_ticket=avg_ticket,
        total_tax=total_tax,
        total_discount=total_discount,
        by_payment_method=by_payment_method,
        by_category=by_category,
        by_user=by_user,
        by_hour=by_hour,
        daily_totals=daily_totals,
    )


@router.get("/stock", response_model=StockReport)
async def get_stock_report(
    filters: ReportFilters = Depends(),
    current_user: User = Depends(require_permission("reports:stock")),
    db: AsyncSession = Depends(get_db),
):
    date_from, date_to = get_date_range(filters.period, filters.date_from, filters.date_to)

    # Total products
    total_products = await db.scalar(select(func.count(Product.id)).where(Product.is_active == True)) or 0

    # Total value at cost
    total_value_cost = await db.scalar(
        select(func.coalesce(func.sum(Product.cost_price * Product.stock_quantity), Decimal("0")))
        .where(Product.is_active == True, Product.track_stock == True)
    ) or Decimal("0")

    # Total value at sale price
    total_value_sale = await db.scalar(
        select(func.coalesce(func.sum(Product.sale_price * Product.stock_quantity), Decimal("0")))
        .where(Product.is_active == True, Product.track_stock == True)
    ) or Decimal("0")

    potential_profit = total_value_sale - total_value_cost

    # Low stock items
    low_stock_result = await db.execute(
        select(Product).where(
            Product.is_active == True,
            Product.track_stock == True,
            Product.stock_quantity <= Product.min_stock_level,
            Product.stock_quantity > 0,
        ).order_by(Product.stock_quantity.asc())
    )
    low_stock_items = [
        LowStockItem(
            product_id=str(p.id),
            sku=p.sku,
            name=p.name,
            category=p.category.name if p.category else None,
            current_stock=p.stock_quantity,
            min_stock=p.min_stock_level,
            unit=p.unit,
        )
        for p in low_stock_result.scalars().all()
    ]

    # Out of stock items
    out_of_stock_result = await db.execute(
        select(Product).where(
            Product.is_active == True,
            Product.track_stock == True,
            Product.stock_quantity <= 0,
        )
    )
    out_of_stock_items = [
        OutOfStockItem(
            product_id=str(p.id),
            sku=p.sku,
            name=p.name,
            category=p.category.name if p.category else None,
            unit=p.unit,
        )
        for p in out_of_stock_result.scalars().all()
    ]

    # Top moving items
    top_moving_result = await db.execute(
        select(
            Product.id,
            Product.sku,
            Product.name,
            func.coalesce(func.sum(SaleItem.quantity), 0).label("quantity_sold"),
            func.coalesce(func.sum(SaleItem.line_total), Decimal("0")).label("total_revenue"),
        )
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Product.id, Product.sku, Product.name)
        .order_by(func.sum(SaleItem.quantity).desc())
        .limit(10)
    )
    top_moving = [
        TopMovingItem(
            product_id=str(row.id),
            sku=row.sku,
            name=row.name,
            quantity_sold=row.quantity_sold,
            total_revenue=row.total_revenue,
        )
        for row in top_moving_result
    ]

    # Stock by category
    category_stock_result = await db.execute(
        select(
            Category.id,
            Category.name,
            func.count(Product.id).label("product_count"),
            func.coalesce(func.sum(Product.stock_quantity), 0).label("total_stock"),
            func.coalesce(func.sum(Product.cost_price * Product.stock_quantity), Decimal("0")).label("total_value"),
        )
        .join(Product, Product.category_id == Category.id)
        .where(Product.is_active == True, Product.track_stock == True)
        .group_by(Category.id, Category.name)
    )
    stock_by_category = [
        CategoryStockSummary(
            category_id=str(row.id),
            category_name=row.name,
            product_count=row.product_count,
            total_stock=row.total_stock,
            total_value=row.total_value,
        )
        for row in category_stock_result
    ]

    return StockReport(
        period=get_period_value(filters.period),
        total_products=total_products,
        total_value_cost=total_value_cost,
        total_value_sale=total_value_sale,
        potential_profit=potential_profit,
        low_stock_items=low_stock_items,
        out_of_stock_items=out_of_stock_items,
        top_moving=top_moving,
        stock_by_category=stock_by_category,
    )


@router.get("/profit", response_model=ProfitReport)
async def get_profit_report(
    filters: ReportFilters = Depends(),
    current_user: User = Depends(require_permission("reports:profit")),
    db: AsyncSession = Depends(get_db),
):
    date_from, date_to = get_date_range(filters.period, filters.date_from, filters.date_to)

    # Gross revenue
    gross_revenue = await db.scalar(
        select(func.coalesce(func.sum(Sale.total), Decimal("0")))
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
    ) or Decimal("0")

    # Cost of goods sold
    cogs_result = await db.execute(
        select(
            Product.id,
            Product.cost_price,
            func.coalesce(func.sum(SaleItem.quantity), 0).label("quantity_sold"),
        )
        .select_from(Product)
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Product.id, Product.cost_price)
    )
    cost_of_goods_sold = sum(
        Decimal(str(row.cost_price)) * row.quantity_sold
        for row in cogs_result
    )

    gross_profit = gross_revenue - cost_of_goods_sold
    gross_margin = (gross_profit / gross_revenue * 100) if gross_revenue > 0 else Decimal("0")

    # Total tax and discount
    total_tax = await db.scalar(
        select(func.coalesce(func.sum(Sale.tax_amount), Decimal("0")))
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
    ) or Decimal("0")

    total_discount = await db.scalar(
        select(func.coalesce(func.sum(Sale.discount_amount), Decimal("0")))
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
    ) or Decimal("0")

    net_profit = gross_profit - total_discount

    # By category
    category_profit_result = await db.execute(
        select(
            Category.id,
            Category.name,
            func.coalesce(func.sum(SaleItem.line_total), Decimal("0")).label("revenue"),
        )
        .select_from(Product)
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .join(Category, Product.category_id == Category.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Category.id, Category.name)
    )

    by_category = []
    for row in category_profit_result:
        cat_cogs = await db.scalar(
            select(func.coalesce(func.sum(Product.cost_price * SaleItem.quantity), Decimal("0")))
            .select_from(Product)
            .join(SaleItem, SaleItem.product_id == Product.id)
            .join(Sale, SaleItem.sale_id == Sale.id)
            .where(
                Sale.created_at >= date_from,
                Sale.created_at <= date_to,
                Sale.sale_status == SaleStatus.COMPLETED,
                Product.category_id == row.id,
            )
        ) or Decimal("0")
        profit = row.revenue - cat_cogs
        margin = (profit / row.revenue * 100) if row.revenue > 0 else Decimal("0")
        by_category.append(CategoryProfitSummary(
            category_id=str(row.id),
            category_name=row.name,
            revenue=row.revenue,
            cost=cat_cogs,
            profit=profit,
            margin_percent=margin,
        ))

    # By product (top 20)
    product_profit_result = await db.execute(
        select(
            Product.id,
            Product.sku,
            Product.name,
            func.coalesce(func.sum(SaleItem.quantity), 0).label("quantity_sold"),
            func.coalesce(func.sum(SaleItem.line_total), Decimal("0")).label("revenue"),
        )
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            Sale.created_at >= date_from,
            Sale.created_at <= date_to,
            Sale.sale_status == SaleStatus.COMPLETED,
        )
        .group_by(Product.id, Product.sku, Product.name)
        .order_by(func.sum(SaleItem.quantity).desc())
        .limit(20)
    )

    by_product = []
    for row in product_profit_result:
        prod_cogs = await db.scalar(
            select(func.coalesce(func.sum(Product.cost_price * SaleItem.quantity), Decimal("0")))
            .select_from(Product)
            .join(SaleItem, SaleItem.product_id == Product.id)
            .join(Sale, SaleItem.sale_id == Sale.id)
            .where(
                Sale.created_at >= date_from,
                Sale.created_at <= date_to,
                Sale.sale_status == SaleStatus.COMPLETED,
                Product.id == row.id,
            )
        ) or Decimal("0")
        profit = row.revenue - prod_cogs
        margin = (profit / row.revenue * 100) if row.revenue > 0 else Decimal("0")
        by_product.append(ProductProfitSummary(
            product_id=str(row.id),
            sku=row.sku,
            name=row.name,
            quantity_sold=row.quantity_sold,
            revenue=row.revenue,
            cost=prod_cogs,
            profit=profit,
            margin_percent=margin,
        ))

    return ProfitReport(
        period=get_period_value(filters.period),
        gross_revenue=gross_revenue,
        cost_of_goods_sold=cost_of_goods_sold,
        gross_profit=gross_profit,
        gross_margin_percent=gross_margin,
        total_tax=total_tax,
        total_discount=total_discount,
        net_profit=net_profit,
        by_category=by_category,
        by_product=by_product,
    )