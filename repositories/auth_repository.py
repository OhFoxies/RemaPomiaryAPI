from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import utc_now
from models.password_reset_token import PasswordResetToken
from models.refresh_token import RefreshToken


class AuthRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create_refresh_token(
		self, user_id: int, token_hash: str, expires_at: datetime
	) -> RefreshToken:
		rt = RefreshToken(
			user_id=user_id,
			token_hash=token_hash,
			expires_at=expires_at,
		)
		self.db.add(rt)
		await self.db.commit()
		await self.db.refresh(rt)
		return rt

	async def get_refresh_token_by_hash(
		self, token_hash: str
	) -> RefreshToken | None:
		stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def revoke_refresh_token(self, rt: RefreshToken) -> None:
		if rt.revoked_at is None:
			rt.revoked_at = utc_now()
			await self.db.commit()

	async def revoke_all_user_refresh_tokens(self, user_id: int) -> None:
		stmt = (
			update(RefreshToken)
			.where(RefreshToken.user_id == user_id)
			.where(RefreshToken.revoked_at.is_(None))
			.values(revoked_at=utc_now())
		)
		await self.db.execute(stmt)
		await self.db.commit()

	async def create_password_reset_token(
		self, user_id: int, token_hash: str, expires_at: datetime
	) -> PasswordResetToken:
		invalidate_stmt = (
			update(PasswordResetToken)
			.where(PasswordResetToken.user_id == user_id)
			.where(PasswordResetToken.used_at.is_(None))
			.values(used_at=utc_now())
		)
		await self.db.execute(invalidate_stmt)

		prt = PasswordResetToken(
			user_id=user_id,
			token_hash=token_hash,
			expires_at=expires_at,
		)
		self.db.add(prt)
		await self.db.commit()
		await self.db.refresh(prt)
		return prt

	async def get_password_reset_by_hash(
		self, token_hash: str
	) -> PasswordResetToken | None:
		stmt = select(PasswordResetToken).where(
			PasswordResetToken.token_hash == token_hash
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()
