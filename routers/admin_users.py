import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import require_admin
from models.user import User
from schemas.user_schema import AdminUserUpdate, UserOut, UserResponse
from services.user_service import UserService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])


@router.get(
	"",
	response_model=list[UserOut],
	summary="Lista i wyszukiwanie użytkowników wraz z firmami (admin)",
)
async def admin_list_users(
	search: str | None = Query(default=None, description="Szukaj po loginie, e-mailu, nazwie firmy lub NIP"),
	role: str | None = Query(default=None),
	is_active: bool | None = Query(default=None),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=500),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await UserService(db).get_users(
		search=search,
		role=role,
		is_active=is_active,
		skip=skip,
		limit=limit,
	)


@router.get(
	"/{user_id}",
	response_model=UserResponse,
	summary="Szczegóły użytkownika, firmy, licencji i zamówień (admin)",
)
async def admin_get_user(
	user_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await UserService(db).get_user(user_id)


@router.patch(
	"/{user_id}",
	response_model=UserResponse,
	summary="Edycja dowolnych danych użytkownika i powiązanej firmy (admin)",
)
async def admin_update_user(
	user_id: int,
	body: AdminUserUpdate,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	updated = await UserService(db).admin_update_user(user_id, body)
	logger.info(
		"Admin #%s updated user #%s (fields=%s)",
		admin.id,
		user_id,
		list(body.model_dump(exclude_none=True).keys()),
	)
	return updated


@router.post(
	"/{user_id}/deactivate",
	response_model=UserResponse,
	summary="Dezaktywacja konta użytkownika i unieważnienie jego sesji (admin)",
)
async def admin_deactivate_user(
	user_id: int,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	updated = await UserService(db).admin_update_user(
		user_id, AdminUserUpdate(is_active=False)
	)
	logger.info("Admin #%s deactivated user #%s", admin.id, user_id)
	return updated


@router.post(
	"/{user_id}/activate",
	response_model=UserResponse,
	summary="Ponowna aktywacja konta użytkownika (admin)",
)
async def admin_activate_user(
	user_id: int,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	updated = await UserService(db).admin_update_user(
		user_id, AdminUserUpdate(is_active=True)
	)
	logger.info("Admin #%s activated user #%s", admin.id, user_id)
	return updated
