import secrets
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.security import (
	LINK_TOKEN_EXPIRE_MINUTES,
	hash_link_token,
	hash_verification_code,
	utc_now,
)
from models.pending_registration import PendingRegistration
from models.verify_codes import VerifyCode
from schemas.verify_code_schema import VerificationSecrets


class AccessCodeRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(
		self, pending: PendingRegistration
	) -> VerificationSecrets:
		raw_code = f"{secrets.randbelow(1_000_000):06d}"
		raw_token = secrets.token_urlsafe(32)

		verify_code = VerifyCode(
			hashed_code=hash_verification_code(raw_code),
			token=hash_link_token(raw_token),
			registration_id=pending.id,
			attempts=0,
			used_at=None,
			expires_at=utc_now() + timedelta(minutes=LINK_TOKEN_EXPIRE_MINUTES),
		)

		self.db.add(verify_code)
		await self.db.commit()
		await self.db.refresh(verify_code)

		return VerificationSecrets(code=raw_code, link_token=raw_token)

	async def get_by_link_token(self, raw_token: str) -> VerifyCode | None:
		token_hash = hash_link_token(raw_token)
		stmt = (
			select(VerifyCode)
			.options(selectinload(VerifyCode.pending_registration))
			.where(VerifyCode.token == token_hash)
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_registration_id(
		self, registration_id: int
	) -> VerifyCode | None:
		stmt = (
			select(VerifyCode)
			.options(selectinload(VerifyCode.pending_registration))
			.where(VerifyCode.registration_id == registration_id)
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def register_bad_attempt(self, verify_code: VerifyCode) -> None:
		verify_code.attempts += 1
		await self.db.commit()
