from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user, require_admin
from models.user import User
from schemas.license_schema import (
	LicenseAuditLogOut,
	LicenseCreateAdmin,
	LicenseDetailOut,
	LicenseOut,
	LicenseRevokeRequest,
	LicenseTransferRequest,
	LicenseUpdateAdmin,
)
from services.license_service import LicenseService

router = APIRouter(tags=["Licenses"])


@router.get(
	"/licenses",
	response_model=list[LicenseOut],
	summary="Lista własnych licencji zalogowanego użytkownika",
)
async def list_my_licenses(
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).list_user_licenses(
		current_user.id, skip=skip, limit=limit
	)


@router.get(
	"/licenses/{license_id}",
	response_model=LicenseOut,
	summary="Szczegóły własnej licencji",
)
async def get_my_license(
	license_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).get_user_license(current_user.id, license_id)


@router.get(
	"/admin/licenses",
	response_model=list[LicenseOut],
	tags=["Admin - Licenses"],
	summary="Wyszukiwanie i lista wszystkich licencji (admin)",
)
async def admin_list_licenses(
	user_id: int | None = Query(default=None, gt=0),
	license_code: str | None = Query(default=None),
	is_activated: bool | None = Query(default=None),
	is_revoked: bool | None = Query(default=None),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).search_admin_licenses(
		user_id=user_id,
		license_code=license_code,
		is_activated=is_activated,
		is_revoked=is_revoked,
		skip=skip,
		limit=limit,
	)


@router.post(
	"/admin/licenses",
	response_model=LicenseDetailOut,
	status_code=status.HTTP_201_CREATED,
	tags=["Admin - Licenses"],
	summary="Ręczne przyznanie licencji użytkownikowi (admin)",
)
async def admin_grant_license(
	body: LicenseCreateAdmin,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).grant_manual_license(admin, body)


@router.get(
	"/admin/licenses/audit-logs",
	response_model=list[LicenseAuditLogOut],
	tags=["Admin - Licenses"],
	summary="Historia operacji na licencjach (admin)",
)
async def admin_license_audit_logs(
	license_id: int | None = Query(default=None, gt=0),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=500),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).list_audit_logs(
		license_id=license_id, skip=skip, limit=limit
	)


@router.get(
	"/admin/licenses/{license_id}",
	response_model=LicenseDetailOut,
	tags=["Admin - Licenses"],
	summary="Szczegóły licencji wraz z historią operacji (admin)",
)
async def admin_get_license(
	license_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).get_admin_license(license_id)


@router.patch(
	"/admin/licenses/{license_id}",
	response_model=LicenseDetailOut,
	tags=["Admin - Licenses"],
	summary="Edycja statusu, urządzenia lub daty wygaśnięcia licencji (admin)",
)
async def admin_update_license(
	license_id: int,
	body: LicenseUpdateAdmin,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).update_license(admin, license_id, body)


@router.post(
	"/admin/licenses/{license_id}/revoke",
	response_model=LicenseDetailOut,
	tags=["Admin - Licenses"],
	summary="Odebranie licencji użytkownikowi (admin)",
)
async def admin_revoke_license(
	license_id: int,
	body: LicenseRevokeRequest | None = None,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	reason = body.reason if body else None
	return await LicenseService(db).revoke_license(admin, license_id, reason=reason)


@router.post(
	"/admin/licenses/{license_id}/transfer",
	response_model=LicenseDetailOut,
	tags=["Admin - Licenses"],
	summary="Przeniesienie licencji pomiędzy użytkownikami (admin)",
)
async def admin_transfer_license(
	license_id: int,
	body: LicenseTransferRequest,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await LicenseService(db).transfer_license(
		admin, license_id, new_user_id=body.new_user_id, note=body.note
	)
