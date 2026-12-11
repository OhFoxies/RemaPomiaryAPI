from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import require_admin
from models.user import User
from schemas.product_schema import (
	LicenseProductCreate,
	LicenseProductOut,
	LicenseProductUpdate,
)
from services.product_service import ProductService

router = APIRouter(tags=["Products"])


@router.get(
	"/products",
	response_model=list[LicenseProductOut],
	summary="Lista dostępnych (aktywnych) pakietów licencyjnych",
)
async def list_available_products(
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).list_public_products(skip=skip, limit=limit)


@router.get(
	"/products/{product_id}",
	response_model=LicenseProductOut,
	summary="Szczegóły dostępnego produktu licencyjnego",
)
async def get_available_product(
	product_id: int,
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).get_public_product(product_id)


@router.get(
	"/admin/products",
	response_model=list[LicenseProductOut],
	tags=["Admin - Products"],
	summary="Lista wszystkich produktów licencyjnych (admin)",
)
async def admin_list_products(
	is_active: bool | None = Query(default=None),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).list_admin_products(
		is_active=is_active, skip=skip, limit=limit
	)


@router.post(
	"/admin/products",
	response_model=LicenseProductOut,
	status_code=status.HTTP_201_CREATED,
	tags=["Admin - Products"],
	summary="Dodanie nowego produktu licencyjnego",
)
async def admin_create_product(
	body: LicenseProductCreate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).create_product(body)


@router.get(
	"/admin/products/{product_id}",
	response_model=LicenseProductOut,
	tags=["Admin - Products"],
	summary="Szczegóły produktu (admin, również nieaktywne)",
)
async def admin_get_product(
	product_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).get_admin_product(product_id)


@router.patch(
	"/admin/products/{product_id}",
	response_model=LicenseProductOut,
	tags=["Admin - Products"],
	summary="Edycja produktu licencyjnego (nie zmienia cen w historycznych zamówieniach)",
)
async def admin_update_product(
	product_id: int,
	body: LicenseProductUpdate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).update_product(product_id, body)


@router.post(
	"/admin/products/{product_id}/deactivate",
	response_model=LicenseProductOut,
	tags=["Admin - Products"],
	summary="Dezaktywacja produktu licencyjnego",
)
async def admin_deactivate_product(
	product_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await ProductService(db).deactivate_product(product_id)
