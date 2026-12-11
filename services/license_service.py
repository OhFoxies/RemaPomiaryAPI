from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import generate_license_code, to_utc, utc_now
from models.license import License
from models.license_audit_log import LicenseAuditLog
from models.user import User
from repositories.license_repository import LicenseRepository
from repositories.user_repository import UserRepository
from schemas.license_schema import (
	LicenseAuditLogOut,
	LicenseCreateAdmin,
	LicenseDetailOut,
	LicenseOut,
	LicenseUpdateAdmin,
)
from services.email_service import EmailService


def compute_refresh_due_at(lic: License):
	if not lic.is_activated:
		return None
	ref_ts = lic.last_refreshed_at or lic.activated_at
	if ref_ts is None:
		return None
	return to_utc(ref_ts) + timedelta(days=settings.LICENSE_OFFLINE_REFRESH_DAYS)


def compute_license_status(lic: License) -> str:
	if not lic.is_activated:
		return "free"
	now = utc_now()
	if lic.expiry_date is not None and to_utc(lic.expiry_date) <= now:
		return "needs_refresh"
	refresh_due = compute_refresh_due_at(lic)
	if refresh_due is not None and refresh_due <= now:
		return "needs_refresh"
	return "occupied"


def serialize_license(lic: License) -> LicenseOut:
	out = LicenseOut.model_validate(lic)
	out.refresh_due_at = compute_refresh_due_at(lic)
	out.computed_status = compute_license_status(lic)
	return out


def serialize_license_detail(lic: License) -> LicenseDetailOut:
	out = LicenseDetailOut.model_validate(lic)
	out.refresh_due_at = compute_refresh_due_at(lic)
	out.computed_status = compute_license_status(lic)
	return out


class LicenseService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.repo = LicenseRepository(db)
		self.user_repo = UserRepository(db)
		self.email_service = EmailService(db)

	async def _unique_license_code(self) -> str:
		for _ in range(10):
			candidate = generate_license_code()
			if await self.repo.get_by_code(candidate) is None:
				return candidate
		raise RuntimeError("Nie udało się wygenerować unikalnego kodu licencji")


	async def list_user_licenses(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[LicenseOut]:
		items = await self.repo.list_by_user(user_id, skip=skip, limit=limit)
		return [serialize_license(lic) for lic in items]

	async def get_user_license(
		self, user_id: int, license_id: int
	) -> LicenseOut:
		lic = await self.repo.get_by_id(license_id)
		if lic is None or lic.user_id != user_id:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono licencji",
			)
		return serialize_license(lic)


	async def search_admin_licenses(
		self,
		user_id: int | None = None,
		license_code: str | None = None,
		is_activated: bool | None = None,
		is_revoked: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[LicenseOut]:
		items = await self.repo.search_all(
			user_id=user_id,
			license_code=license_code,
			is_activated=is_activated,
			is_revoked=is_revoked,
			skip=skip,
			limit=limit,
		)
		return [serialize_license(lic) for lic in items]

	async def get_admin_license(self, license_id: int) -> LicenseDetailOut:
		lic = await self.repo.get_by_id(license_id, with_audit=True)
		if lic is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono licencji",
			)
		return serialize_license_detail(lic)

	async def grant_manual_license(
		self, admin: User, data: LicenseCreateAdmin
	) -> LicenseDetailOut:
		target_user = await self.user_repo.get_by_id(data.user_id)
		if target_user is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Docelowy użytkownik nie istnieje",
			)

		now = utc_now()
		expiry = to_utc(data.expiry_date) if data.expiry_date is not None else None
		code = await self._unique_license_code()

		lic = License(
			user_id=target_user.id,
			expiry_date=expiry,
			is_activated=data.is_activated,
			device=data.device,
			license_code=code,
			product_id=data.product_id,
			is_revoked=False,
			activated_at=now if data.is_activated else None,
			last_refreshed_at=now if data.is_activated else None,
		)
		self.db.add(lic)
		await self.db.flush()

		audit = LicenseAuditLog(
			license_id=lic.id,
			actor_user_id=admin.id,
			action="granted_manual",
			previous_user_id=None,
			new_user_id=target_user.id,
			details=data.note or "Ręczne przyznanie licencji przez administratora",
		)
		self.db.add(audit)
		await self.db.commit()

		await self.email_service.send_license_granted(
			email=target_user.email,
			license_code=lic.license_code,
			expiry_date_str=expiry.strftime("%Y-%m-%d") if expiry is not None else "Dożywotnia",
		)
		return await self.get_admin_license(lic.id)

	async def revoke_license(
		self, admin: User, license_id: int, reason: str | None = None
	) -> LicenseDetailOut:
		lic = await self.repo.get_by_id(license_id)
		if lic is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono licencji",
			)
		if lic.is_revoked:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Licencja została już odebrana",
			)

		lic.is_revoked = True
		lic.is_activated = False
		lic.activated_at = None
		lic.last_refreshed_at = None

		audit = LicenseAuditLog(
			license_id=lic.id,
			actor_user_id=admin.id,
			action="revoked",
			previous_user_id=lic.user_id,
			new_user_id=lic.user_id,
			details=reason or "Odebranie licencji przez administratora",
		)
		self.db.add(audit)
		await self.db.commit()

		owner = await self.user_repo.get_by_id(lic.user_id)
		if owner is not None:
			await self.email_service.send_license_revoked(
				email=owner.email,
				license_code=lic.license_code,
				reason=reason,
			)
		return await self.get_admin_license(lic.id)

	async def update_license(
		self, admin: User, license_id: int, data: LicenseUpdateAdmin
	) -> LicenseDetailOut:
		lic = await self.repo.get_by_id(license_id)
		if lic is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono licencji",
			)

		changes: list[str] = []
		if data.expiry_date is not None:
			new_exp = to_utc(data.expiry_date)
			changes.append(f"expiry_date -> {new_exp.isoformat()}")
			lic.expiry_date = new_exp
		if data.is_revoked is not None:
			changes.append(f"is_revoked -> {data.is_revoked}")
			lic.is_revoked = data.is_revoked
			if data.is_revoked:
				lic.is_activated = False
				lic.activated_at = None
				lic.last_refreshed_at = None
		if data.is_activated is not None:
			if data.is_activated and lic.is_revoked:
				raise HTTPException(
					status_code=status.HTTP_409_CONFLICT,
					detail="Nie można aktywować odebranej licencji",
				)
			changes.append(f"is_activated -> {data.is_activated}")
			lic.is_activated = data.is_activated
			if data.is_activated:
				now = utc_now()
				lic.activated_at = lic.activated_at or now
				lic.last_refreshed_at = now
			else:
				lic.activated_at = None
				lic.last_refreshed_at = None
				if data.device is None:
					lic.device = None
		if data.device is not None:
			changes.append(f"device -> {data.device}")
			lic.device = data.device

		detail_str = "; ".join(changes) if changes else "Brak zmian"
		if data.note:
			detail_str = f"{detail_str} ({data.note})"

		audit = LicenseAuditLog(
			license_id=lic.id,
			actor_user_id=admin.id,
			action="updated",
			previous_user_id=lic.user_id,
			new_user_id=lic.user_id,
			details=detail_str,
		)
		self.db.add(audit)
		await self.db.commit()
		return await self.get_admin_license(lic.id)

	async def transfer_license(
		self,
		admin: User,
		license_id: int,
		new_user_id: int,
		note: str | None = None,
	) -> LicenseDetailOut:
		lic = await self.repo.get_by_id(license_id)
		if lic is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono licencji",
			)
		if lic.user_id == new_user_id:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Licencja jest już przypisana do tego użytkownika",
			)
		target_user = await self.user_repo.get_by_id(new_user_id)
		if target_user is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Docelowy użytkownik nie istnieje",
			)

		previous_user_id = lic.user_id
		lic.user_id = new_user_id

		audit = LicenseAuditLog(
			license_id=lic.id,
			actor_user_id=admin.id,
			action="transferred",
			previous_user_id=previous_user_id,
			new_user_id=new_user_id,
			details=note or f"Przeniesienie licencji z użytkownika #{previous_user_id} na #{new_user_id}",
		)
		self.db.add(audit)
		await self.db.commit()

		await self.email_service.send_license_granted(
			email=target_user.email,
			license_code=lic.license_code,
			expiry_date_str=(
				to_utc(lic.expiry_date).strftime("%Y-%m-%d")
				if lic.expiry_date is not None
				else "Dożywotnia"
			),
		)
		return await self.get_admin_license(lic.id)

	async def list_audit_logs(
		self, license_id: int | None = None, skip: int = 0, limit: int = 100
	) -> list[LicenseAuditLogOut]:
		logs = await self.repo.list_audit_logs(
			license_id=license_id, skip=skip, limit=limit
		)
		return [LicenseAuditLogOut.model_validate(item) for item in logs]
