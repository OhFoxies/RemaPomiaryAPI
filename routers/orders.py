from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user, require_admin
from models.user import User
from schemas.order_schema import (
	BankTransferDetailsOut,
	OrderAdminCancelRequest,
	OrderApproveRequest,
	OrderConfirmPaymentRequest,
	OrderCreate,
	OrderOut,
	OrderRejectRequest,
)
from services.order_service import OrderService

router = APIRouter(tags=["Orders"])


@router.post(
	"/orders",
	response_model=OrderOut,
	status_code=status.HTTP_201_CREATED,
	summary="Złożenie nowego zamówienia na pakiety licencyjne",
)
async def create_order(
	body: OrderCreate,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).create_order(current_user, body)


@router.get(
	"/orders",
	response_model=list[OrderOut],
	summary="Lista własnych zamówień zalogowanego użytkownika",
)
async def list_my_orders(
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).list_user_orders(
		current_user.id, skip=skip, limit=limit
	)


@router.get(
	"/orders/{order_id}",
	response_model=OrderOut,
	summary="Szczegóły własnego zamówienia",
)
async def get_my_order(
	order_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).get_user_order(current_user.id, order_id)


@router.get(
	"/orders/{order_id}/transfer-details",
	response_model=BankTransferDetailsOut,
	summary="Dane do przelewu tradycyjnego dla zatwierdzonego zamówienia",
)
async def get_order_transfer_details(
	order_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).get_transfer_details(current_user.id, order_id)


@router.post(
	"/orders/{order_id}/cancel",
	response_model=OrderOut,
	summary="Anulowanie własnego zamówienia (gdy status na to pozwala)",
)
async def cancel_my_order(
	order_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).cancel_user_order(current_user, order_id)


@router.get(
	"/admin/orders",
	response_model=list[OrderOut],
	tags=["Admin - Orders"],
	summary="Lista wszystkich zamówień z filtrowaniem (admin)",
)
async def admin_list_orders(
	status_filter: str | None = Query(default=None, alias="status"),
	user_id: int | None = Query(default=None, gt=0),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).list_all_orders(
		status_filter=status_filter, user_id=user_id, skip=skip, limit=limit
	)


@router.get(
	"/admin/orders/{order_id}",
	response_model=OrderOut,
	tags=["Admin - Orders"],
	summary="Szczegóły zamówienia (admin)",
)
async def admin_get_order(
	order_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).get_admin_order(order_id)


@router.post(
	"/admin/orders/{order_id}/approve",
	response_model=OrderOut,
	tags=["Admin - Orders"],
	summary="Zatwierdzenie zamówienia i wysłanie danych do przelewu",
)
async def admin_approve_order(
	order_id: int,
	body: OrderApproveRequest | None = None,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	note = body.admin_note if body else None
	return await OrderService(db).approve_order(order_id, admin_note=note)


@router.post(
	"/admin/orders/{order_id}/reject",
	response_model=OrderOut,
	tags=["Admin - Orders"],
	summary="Odrzucenie zamówienia (admin)",
)
async def admin_reject_order(
	order_id: int,
	body: OrderRejectRequest,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await OrderService(db).reject_order(order_id, reason=body.reason)


@router.post(
	"/admin/orders/{order_id}/confirm-payment",
	response_model=OrderOut,
	tags=["Admin - Orders"],
	summary="Potwierdzenie zaksięgowania przelewu i atomowe przyznanie dożywotnich licencji",
)
async def admin_confirm_payment(
	order_id: int,
	body: OrderConfirmPaymentRequest | None = None,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	note = body.admin_note if body else None
	return await OrderService(db).confirm_payment(
		admin=admin, order_id=order_id, admin_note=note
	)


@router.post(
	"/admin/orders/{order_id}/cancel",
	response_model=OrderOut,
	tags=["Admin - Orders"],
	summary="Anulowanie nieopłaconego zamówienia przez administratora",
)
async def admin_cancel_order(
	order_id: int,
	body: OrderAdminCancelRequest | None = None,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	reason = body.reason if body else None
	return await OrderService(db).admin_cancel_order(order_id, reason=reason)
