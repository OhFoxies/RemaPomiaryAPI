from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user, require_admin
from models.user import User
from schemas.discount_schema import (
	DiscountCodeCreate,
	DiscountCodeOut,
	DiscountCodeUpdate,
	DiscountValidateRequest,
	DiscountValidateResponse,
)
from services.discount_service import DiscountService

router = APIRouter(tags=["Discounts"])


@router.post(
	"/discounts/validate",
	response_model=DiscountValidateResponse,
	summary="Walidacja kodu rabatowego i podgląd kwoty po rabacie",
)
async def validate_discount_code(
	body: DiscountValidateRequest,
	_current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).validate_for_preview(
		body.code, body.subtotal_amount
	)


@router.get(
	"/admin/discounts",
	response_model=list[DiscountCodeOut],
	tags=["Admin - Discounts"],
	summary="Lista kodów rabatowych (admin)",
)
async def admin_list_discounts(
	is_active: bool | None = Query(default=None),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).list_discounts(
		is_active=is_active, skip=skip, limit=limit
	)


@router.post(
	"/admin/discounts",
	response_model=DiscountCodeOut,
	status_code=status.HTTP_201_CREATED,
	tags=["Admin - Discounts"],
	summary="Utworzenie nowego kodu rabatowego (admin)",
)
async def admin_create_discount(
	body: DiscountCodeCreate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).create_discount(body)


@router.get(
	"/admin/discounts/{discount_id}",
	response_model=DiscountCodeOut,
	tags=["Admin - Discounts"],
	summary="Szczegóły i statystyki użycia kodu rabatowego (admin)",
)
async def admin_get_discount(
	discount_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).get_discount(discount_id)


@router.patch(
	"/admin/discounts/{discount_id}",
	response_model=DiscountCodeOut,
	tags=["Admin - Discounts"],
	summary="Edycja kodu rabatowego (admin)",
)
async def admin_update_discount(
	discount_id: int,
	body: DiscountCodeUpdate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).update_discount(discount_id, body)


@router.post(
	"/admin/discounts/{discount_id}/deactivate",
	response_model=DiscountCodeOut,
	tags=["Admin - Discounts"],
	summary="Dezaktywacja kodu rabatowego (admin)",
)
async def admin_deactivate_discount(
	discount_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await DiscountService(db).deactivate_discount(discount_id)
