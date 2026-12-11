from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.license import License
from models.license_audit_log import LicenseAuditLog


class LicenseRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def get_by_id(
		self, license_id: int, with_audit: bool = False
	) -> License | None:
		stmt = select(License).where(License.id == license_id)
		if with_audit:
			stmt = stmt.options(selectinload(License.audit_logs))
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_code(self, code: str) -> License | None:
		stmt = select(License).where(License.license_code == code)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_by_user(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[License]:
		stmt = (
			select(License)
			.where(License.user_id == user_id)
			.order_by(License.created_at.desc(), License.id.desc())
			.offset(skip)
			.limit(limit)
		)
		return list((await self.db.execute(stmt)).scalars().all())

	async def search_all(
		self,
		user_id: int | None = None,
		license_code: str | None = None,
		is_activated: bool | None = None,
		is_revoked: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[License]:
		stmt = select(License).order_by(License.created_at.desc(), License.id.desc())
		if user_id is not None:
			stmt = stmt.where(License.user_id == user_id)
		if license_code:
			stmt = stmt.where(License.license_code.ilike(f"%{license_code.strip()}%"))
		if is_activated is not None:
			stmt = stmt.where(License.is_activated.is_(is_activated))
		if is_revoked is not None:
			stmt = stmt.where(License.is_revoked.is_(is_revoked))
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def list_audit_logs(
		self,
		license_id: int | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[LicenseAuditLog]:
		stmt = select(LicenseAuditLog).order_by(
			LicenseAuditLog.created_at.desc(), LicenseAuditLog.id.desc()
		)
		if license_id is not None:
			stmt = stmt.where(LicenseAuditLog.license_id == license_id)
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())
