from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import uuid

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission
from app.models.user import User
from app.models.settings import CompanySettings, TaxConfig, PosConfig, PrinterConfig
from app.schemas.settings import (
    CompanySettingsUpdate,
    CompanySettingsResponse,
    TaxConfigCreate,
    TaxConfigUpdate,
    TaxConfigResponse,
    PosConfigUpdate,
    PosConfigResponse,
    PrinterConfigCreate,
    PrinterConfigUpdate,
    PrinterConfigResponse,
)
from app.schemas.common import Message

router = APIRouter()


# Company Settings
@router.get("/company", response_model=CompanySettingsResponse)
async def get_company_settings(
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(CompanySettings))
    settings = result.scalar_one_or_none()

    if not settings:
        # Create default
        settings = CompanySettings(name="Mi Empresa")
        db.add(settings)
        await db.commit()
        await db.refresh(settings)

    return CompanySettingsResponse.model_validate(settings)


@router.patch("/company", response_model=CompanySettingsResponse)
async def update_company_settings(
    data: CompanySettingsUpdate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(CompanySettings))
    settings = result.scalar_one_or_none()

    if not settings:
        settings = CompanySettings(name="Mi Empresa")
        db.add(settings)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)

    await db.commit()
    await db.refresh(settings)
    return CompanySettingsResponse.model_validate(settings)


# Tax Configs
@router.get("/taxes", response_model=List[TaxConfigResponse])
async def list_tax_configs(
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(TaxConfig).order_by(TaxConfig.rate)
    if is_active is not None:
        query = query.where(TaxConfig.is_active == is_active)
    result = await db.execute(query)
    return [TaxConfigResponse.model_validate(t) for t in result.scalars().all()]


@router.post("/taxes", response_model=TaxConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_tax_config(
    data: TaxConfigCreate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    # If setting as default, unset other defaults
    if data.is_default:
        result = await db.execute(select(TaxConfig).where(TaxConfig.is_default == True))
        for tax in result.scalars().all():
            tax.is_default = False

    tax = TaxConfig(**data.model_dump())
    db.add(tax)
    await db.commit()
    await db.refresh(tax)
    return TaxConfigResponse.model_validate(tax)


@router.get("/taxes/{tax_id}", response_model=TaxConfigResponse)
async def get_tax_config(
    tax_id: uuid.UUID,
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(TaxConfig).where(TaxConfig.id == tax_id))
    tax = result.scalar_one_or_none()

    if not tax:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impuesto no encontrada",
        )

    return TaxConfigResponse.model_validate(tax)


@router.patch("/taxes/{tax_id}", response_model=TaxConfigResponse)
async def update_tax_config(
    tax_id: uuid.UUID,
    data: TaxConfigUpdate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(TaxConfig).where(TaxConfig.id == tax_id))
    tax = result.scalar_one_or_none()

    if not tax:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impuesto no encontrada",
        )

    if data.is_default is True:
        result = await db.execute(select(TaxConfig).where(TaxConfig.is_default == True, TaxConfig.id != tax_id))
        for t in result.scalars().all():
            t.is_default = False

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tax, field, value)

    await db.commit()
    await db.refresh(tax)
    return TaxConfigResponse.model_validate(tax)


@router.delete("/taxes/{tax_id}", response_model=Message)
async def delete_tax_config(
    tax_id: uuid.UUID,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(TaxConfig).where(TaxConfig.id == tax_id))
    tax = result.scalar_one_or_none()

    if not tax:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impuesto no encontrada",
        )

    if tax.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el impuesto por defecto",
        )

    await db.delete(tax)
    await db.commit()
    return Message(message="Configuración de impuesto eliminada")


# POS Config
@router.get("/pos", response_model=PosConfigResponse)
async def get_pos_config(
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PosConfig))
    config = result.scalar_one_or_none()

    if not config:
        config = PosConfig()
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return PosConfigResponse.model_validate(config)


@router.patch("/pos", response_model=PosConfigResponse)
async def update_pos_config(
    data: PosConfigUpdate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PosConfig))
    config = result.scalar_one_or_none()

    if not config:
        config = PosConfig()
        db.add(config)

    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "quick_products" and value is not None:
            value = [str(product_id) for product_id in value]
        setattr(config, field, value)

    await db.commit()
    await db.refresh(config)
    return PosConfigResponse.model_validate(config)


# Printer Configs
@router.get("/printers", response_model=List[PrinterConfigResponse])
async def list_printer_configs(
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(PrinterConfig).order_by(PrinterConfig.name)
    if is_active is not None:
        query = query.where(PrinterConfig.is_active == is_active)
    result = await db.execute(query)
    return [PrinterConfigResponse.model_validate(p) for p in result.scalars().all()]


@router.post("/printers", response_model=PrinterConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_printer_config(
    data: PrinterConfigCreate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    if data.is_default:
        result = await db.execute(select(PrinterConfig).where(PrinterConfig.is_default == True))
        for printer in result.scalars().all():
            printer.is_default = False

    printer = PrinterConfig(**data.model_dump())
    db.add(printer)
    await db.commit()
    await db.refresh(printer)
    return PrinterConfigResponse.model_validate(printer)


@router.get("/printers/{printer_id}", response_model=PrinterConfigResponse)
async def get_printer_config(
    printer_id: uuid.UUID,
    current_user: User = Depends(require_permission("settings:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PrinterConfig).where(PrinterConfig.id == printer_id))
    printer = result.scalar_one_or_none()

    if not printer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impresora no encontrada",
        )

    return PrinterConfigResponse.model_validate(printer)


@router.patch("/printers/{printer_id}", response_model=PrinterConfigResponse)
async def update_printer_config(
    printer_id: uuid.UUID,
    data: PrinterConfigUpdate,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PrinterConfig).where(PrinterConfig.id == printer_id))
    printer = result.scalar_one_or_none()

    if not printer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impresora no encontrada",
        )

    if data.is_default is True:
        result = await db.execute(select(PrinterConfig).where(PrinterConfig.is_default == True, PrinterConfig.id != printer_id))
        for p in result.scalars().all():
            p.is_default = False

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(printer, field, value)

    await db.commit()
    await db.refresh(printer)
    return PrinterConfigResponse.model_validate(printer)


@router.delete("/printers/{printer_id}", response_model=Message)
async def delete_printer_config(
    printer_id: uuid.UUID,
    current_user: User = Depends(require_permission("settings:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PrinterConfig).where(PrinterConfig.id == printer_id))
    printer = result.scalar_one_or_none()

    if not printer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Configuración de impresora no encontrada",
        )

    if printer.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar la impresora por defecto",
        )

    await db.delete(printer)
    await db.commit()
    return Message(message="Configuración de impresora eliminada")