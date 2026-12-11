import secrets
from datetime import timedelta

import jwt
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import (
	ACCESS_TOKEN_EXPIRE_MINUTES,
	PASSWORD_RESET_EXPIRE_MINUTES,
	create_access_token,
	create_refresh_token,
	decode_refresh_token,
	hash_password,
	hash_token,
	to_utc,
	utc_now,
	verify_password,
)
from models.companies import Company
from models.user import User
from repositories.auth_repository import AuthRepository
from repositories.user_repository import UserRepository
from schemas.auth_schema import (
	ChangePasswordRequest,
	TokenPairResponse,
)
from schemas.user_schema import CompanyUpdate, UserProfileUpdate
from services.email_service import EmailService


class AuthService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.user_repo = UserRepository(db)
		self.auth_repo = AuthRepository(db)
		self.email_service = EmailService(db)

	async def _issue_token_pair(self, user: User) -> TokenPairResponse:
		access_token = create_access_token(user.id, role=user.role)
		refresh_token, refresh_exp = create_refresh_token(user.id)
		await self.auth_repo.create_refresh_token(
			user_id=user.id,
			token_hash=hash_token(refresh_token),
			expires_at=refresh_exp,
		)
		return TokenPairResponse(
			access_token=access_token,
			refresh_token=refresh_token,
			expires_in_minutes=ACCESS_TOKEN_EXPIRE_MINUTES,
		)

	async def login(self, identifier: str, password: str) -> TokenPairResponse:
		user = await self.user_repo.get_by_login_or_email(identifier)
		if user is None or not verify_password(password, user.password):
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Nieprawidłowy login/e-mail lub hasło",
			)
		if not user.is_active:
			raise HTTPException(
				status_code=status.HTTP_403_FORBIDDEN,
				detail="Konto użytkownika jest nieaktywne",
			)
		return await self._issue_token_pair(user)

	async def refresh(self, raw_refresh_token: str) -> TokenPairResponse:
		try:
			payload = decode_refresh_token(raw_refresh_token)
			user_id = int(payload["sub"])
		except (jwt.InvalidTokenError, KeyError, ValueError):
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Nieprawidłowy lub wygasły refresh token",
			)

		token_hash = hash_token(raw_refresh_token)
		stored = await self.auth_repo.get_refresh_token_by_hash(token_hash)
		if stored is None or stored.revoked_at is not None:
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Refresh token został unieważniony lub nie istnieje",
			)

		if to_utc(stored.expires_at) <= utc_now():
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Refresh token wygasł",
			)

		user = await self.user_repo.get_by_id(user_id)
		if user is None or not user.is_active:
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Użytkownik nie istnieje lub jest nieaktywny",
			)

		await self.auth_repo.revoke_refresh_token(stored)
		return await self._issue_token_pair(user)

	async def logout(self, raw_refresh_token: str) -> None:
		token_hash = hash_token(raw_refresh_token)
		stored = await self.auth_repo.get_refresh_token_by_hash(token_hash)
		if stored is not None:
			await self.auth_repo.revoke_refresh_token(stored)

	async def logout_all(self, user_id: int) -> None:
		await self.auth_repo.revoke_all_user_refresh_tokens(user_id)

	async def get_profile(self, user_id: int) -> User:
		user = await self.user_repo.get_full_profile(user_id)
		if user is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono użytkownika",
			)
		return user

	async def update_profile(
		self, user: User, data: UserProfileUpdate
	) -> User:
		new_email = data.email if data.email is not None else user.email
		new_login = data.login if data.login is not None else user.login

		if (data.email is not None or data.login is not None) and (
			await self.user_repo.exists_by_email_or_login(
				new_email, new_login, exclude_user_id=user.id
			)
		):
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Podany e-mail lub login jest już używany",
			)

		if data.login is not None:
			user.login = data.login
		if data.email is not None:
			user.email = data.email

		await self.user_repo.save(user)
		return await self.get_profile(user.id)

	async def update_company(self, user: User, data: CompanyUpdate) -> Company:
		company = await self.user_repo.get_company_by_id(user.company_id)
		if company is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono powiązanej firmy",
			)

		updates = data.model_dump(exclude_none=True)
		for field, val in updates.items():
			setattr(company, field, val)

		await self.user_repo.save(company)
		return company

	async def change_password(
		self, user: User, data: ChangePasswordRequest
	) -> None:
		if not verify_password(data.current_password, user.password):
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Aktualne hasło jest nieprawidłowe",
			)
		user.password = hash_password(data.new_password)
		await self.user_repo.save(user)
		await self.auth_repo.revoke_all_user_refresh_tokens(user.id)

	async def request_password_reset(self, email: str) -> None:
		user = await self.user_repo.get_by_email(email)
		if user is None or not user.is_active:
			return

		raw_token = secrets.token_urlsafe(32)
		expires_at = utc_now() + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES)
		await self.auth_repo.create_password_reset_token(
			user_id=user.id,
			token_hash=hash_token(raw_token),
			expires_at=expires_at,
		)
		await self.email_service.send_password_reset(
			email=user.email,
			login=user.login,
			raw_token=raw_token,
		)

	async def confirm_password_reset(
		self, raw_token: str, new_password: str
	) -> None:
		token_hash = hash_token(raw_token)
		prt = await self.auth_repo.get_password_reset_by_hash(token_hash)
		if prt is None or prt.used_at is not None:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Nieprawidłowy lub wykorzystany token resetu hasła",
			)
		if to_utc(prt.expires_at) <= utc_now():
			raise HTTPException(
				status_code=status.HTTP_410_GONE,
				detail="Token resetu hasła wygasł",
			)

		user = await self.user_repo.get_by_id(prt.user_id)
		if user is None or not user.is_active:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Konto użytkownika nie istnieje lub jest nieaktywne",
			)

		prt.used_at = utc_now()
		user.password = hash_password(new_password)
		await self.db.commit()
		await self.auth_repo.revoke_all_user_refresh_tokens(user.id)
