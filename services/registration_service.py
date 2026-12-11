import jwt
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import (
	MAX_VERIFICATION_ATTEMPTS,
	REGISTRATION_TOKEN_EXPIRE_MINUTES,
	create_access_token,
	create_refresh_token,
	create_registration_token,
	decode_registration_token,
	hash_password,
	hash_token,
	hash_verification_code,
	safe_compare,
	to_utc,
	utc_now,
)
from models.verify_codes import VerifyCode
from repositories.access_code_repository import AccessCodeRepository
from repositories.auth_repository import AuthRepository
from repositories.registration_repository import RegistrationRepository
from repositories.user_repository import UserRepository
from schemas.registration_schema import (
	RegistrationCreate,
	RegistrationResponse,
	VerificationResponse,
)
from schemas.verify_code_schema import VerificationSecrets
from services.email_service import EmailService


class RegistrationService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.registration_repository = RegistrationRepository(db)
		self.access_code_repository = AccessCodeRepository(db)
		self.user_repository = UserRepository(db)
		self.auth_repository = AuthRepository(db)
		self.email_service = EmailService(db)

	async def create_account(self, data: RegistrationCreate):
		if await self.user_repository.exists_by_email_or_login(
			data.email, data.login
		):
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Użytkownik o podanym emailu lub loginie już istnieje",
			)

		old_pending = (
			await self.registration_repository.get_active_pending_by_email_or_login(
				data.email, data.login
			)
		)
		if old_pending is not None:
			await self.registration_repository.delete_pending(old_pending)

		values = data.model_dump()
		values["password"] = hash_password(data.password)
		values["role"] = "user"
		pending = await self.registration_repository.create_pending(values)

		secrets_data: VerificationSecrets = await self.access_code_repository.create(
			pending
		)
		registration_token = create_registration_token(pending.id)

		await self.email_service.send_registration_verification(
			email=pending.email,
			company_name=pending.company_name,
			code=secrets_data.code,
			link_token=secrets_data.link_token,
		)

		return pending, secrets_data, registration_token

	def build_registration_response(
		self, registration_token: str
	) -> RegistrationResponse:
		return RegistrationResponse(
			message=(
				"Rejestracja rozpoczęta. Sprawdź e-mail - znajdziesz tam kod "
				"oraz link weryfikacyjny."
			),
			registration_token=registration_token,
			expires_in_minutes=REGISTRATION_TOKEN_EXPIRE_MINUTES,
		)

	@staticmethod
	def _check_usable(verify_code: VerifyCode) -> None:
		if verify_code.used_at is not None:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Ta rejestracja została już zweryfikowana",
			)

		if to_utc(verify_code.expires_at) <= utc_now():
			raise HTTPException(
				status_code=status.HTTP_410_GONE,
				detail="Kod i link weryfikacyjny wygasły. Rozpocznij rejestrację ponownie.",
			)

	async def _finish(self, verify_code: VerifyCode) -> VerificationResponse:
		user = await self.registration_repository.finalize_registration(
			verify_code.pending_registration, verify_code
		)
		access_token = create_access_token(user.id, role=user.role)
		refresh_token, refresh_exp = create_refresh_token(user.id)
		await self.auth_repository.create_refresh_token(
			user_id=user.id,
			token_hash=hash_token(refresh_token),
			expires_at=refresh_exp,
		)

		await self.email_service.send_account_activated(
			email=user.email,
			login=user.login,
		)

		return VerificationResponse(
			message="Konto zostało utworzone i użytkownik jest zalogowany.",
			access_token=access_token,
			refresh_token=refresh_token,
			user_id=user.id,
			login=user.login,
			role=user.role,
		)

	async def verify_by_link(self, raw_token: str) -> VerificationResponse:
		verify_code = await self.access_code_repository.get_by_link_token(raw_token)
		if verify_code is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nieprawidłowy lub już użyty link weryfikacyjny",
			)

		self._check_usable(verify_code)
		return await self._finish(verify_code)

	async def verify_by_code(
		self, registration_token: str, code: str
	) -> VerificationResponse:
		try:
			payload = decode_registration_token(registration_token)
			registration_id = int(payload["sub"])
		except (jwt.InvalidTokenError, KeyError, ValueError):
			raise HTTPException(
				status_code=status.HTTP_401_UNAUTHORIZED,
				detail="Nieprawidłowy lub wygasły token rejestracji. Rozpocznij rejestrację ponownie.",
			)

		verify_code = await self.access_code_repository.get_by_registration_id(
			registration_id
		)
		if verify_code is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono weryfikacji dla tego tokenu",
			)

		self._check_usable(verify_code)

		if verify_code.attempts >= MAX_VERIFICATION_ATTEMPTS:
			raise HTTPException(
				status_code=status.HTTP_429_TOO_MANY_REQUESTS,
				detail="Wykorzystano zbyt wiele prób. Rozpocznij rejestrację ponownie.",
			)

		if not safe_compare(hash_verification_code(code), verify_code.hashed_code):
			await self.access_code_repository.register_bad_attempt(verify_code)
			left = MAX_VERIFICATION_ATTEMPTS - verify_code.attempts
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail=f"Nieprawidłowy kod weryfikacyjny. Pozostało prób: {left}.",
			)

		return await self._finish(verify_code)
