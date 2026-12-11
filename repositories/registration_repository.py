from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.security import utc_now
from models.companies import Company
from models.pending_registration import PendingRegistration
from models.user import User
from models.verify_codes import VerifyCode


class RegistrationRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create_pending(self, data: dict) -> PendingRegistration:
		pending = PendingRegistration(**data)
		self.db.add(pending)
		await self.db.commit()
		await self.db.refresh(pending)
		return pending

	async def get_pending_by_id(
		self, registration_id: int
	) -> PendingRegistration | None:
		stmt = select(PendingRegistration).where(
			PendingRegistration.id == registration_id
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_active_pending_by_email_or_login(
		self, email: str, login: str
	) -> PendingRegistration | None:
		stmt = (
			select(PendingRegistration)
			.join(VerifyCode)
			.options(selectinload(PendingRegistration.verify_code))
			.where(
				or_(
					func.lower(PendingRegistration.email) == email.strip().lower(),
					PendingRegistration.login == login.strip(),
				)
			)
			.where(VerifyCode.used_at.is_(None))
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def delete_pending(self, pending: PendingRegistration) -> None:
		await self.db.delete(pending)
		await self.db.commit()

	async def finalize_registration(
		self, pending: PendingRegistration, verify_code: VerifyCode
	) -> User:
		company = Company(
			company_name=pending.company_name,
			nip=pending.nip,
			street=pending.street,
			city=pending.city,
			postal_code=pending.postal_code,
		)
		self.db.add(company)
		await self.db.flush()

		now = utc_now()
		user = User(
			login=pending.login,
			email=pending.email.lower(),
			password=pending.password,
			role="user",
			is_active=True,
			company_id=company.id,
			created_at=now,
			terms_accepted_at=now if pending.terms_accepted else None,
			license_agreement_accepted_at=(
				now if pending.license_agreement_accepted else None
			),
		)
		self.db.add(user)
		verify_code.used_at = now

		await self.db.commit()
		await self.db.refresh(user)
		return user
