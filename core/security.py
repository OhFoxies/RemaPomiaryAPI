import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from core.config import settings

SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS
REGISTRATION_TOKEN_EXPIRE_MINUTES = settings.REGISTRATION_TOKEN_EXPIRE_MINUTES
LINK_TOKEN_EXPIRE_MINUTES = settings.LINK_TOKEN_EXPIRE_MINUTES
PASSWORD_RESET_EXPIRE_MINUTES = settings.PASSWORD_RESET_EXPIRE_MINUTES
MAX_VERIFICATION_ATTEMPTS = settings.MAX_VERIFICATION_ATTEMPTS
VERIFICATION_CODE_SECRET = settings.VERIFICATION_CODE_SECRET

_PBKDF2_ITERATIONS = 200_000
_LICENSE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def utc_now() -> datetime:
	return datetime.now(timezone.utc)


def to_utc(value: datetime) -> datetime:
	if value.tzinfo is None:
		return value.replace(tzinfo=timezone.utc)
	return value.astimezone(timezone.utc)


def hash_password(password: str) -> str:
	salt = secrets.token_bytes(16)
	password_hash = hashlib.pbkdf2_hmac(
		"sha256",
		password.encode("utf-8"),
		salt,
		_PBKDF2_ITERATIONS,
	)
	return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${password_hash.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
	try:
		algorithm, iterations, salt_hex, expected_hex = stored_hash.split("$")
		if algorithm != "pbkdf2_sha256":
			return False

		calculated = hashlib.pbkdf2_hmac(
			"sha256",
			password.encode("utf-8"),
			bytes.fromhex(salt_hex),
			int(iterations),
		)
		return hmac.compare_digest(calculated.hex(), expected_hex)
	except (ValueError, TypeError):
		return False


def _create_token(
	purpose: str,
	subject: str,
	delta: timedelta,
	extra_claims: dict | None = None,
) -> tuple[str, datetime]:
	now = utc_now()
	expires_at = now + delta
	payload = {
		"sub": subject,
		"purpose": purpose,
		"iat": now,
		"exp": expires_at,
	}
	if extra_claims:
		payload.update(extra_claims)
	token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
	return token, expires_at


def create_access_token(user_id: int, role: str | None = None) -> str:
	claims = {"role": role} if role else None
	token, _ = _create_token(
		"access",
		str(user_id),
		timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
		extra_claims=claims,
	)
	return token


def create_refresh_token(user_id: int) -> tuple[str, datetime]:
	return _create_token(
		"refresh",
		str(user_id),
		timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
		extra_claims={"jti": secrets.token_urlsafe(16)},
	)


def create_registration_token(registration_id: int) -> str:
	token, _ = _create_token(
		"registration",
		str(registration_id),
		timedelta(minutes=REGISTRATION_TOKEN_EXPIRE_MINUTES),
	)
	return token


def decode_token(token: str, expected_purpose: str) -> dict:
	payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
	if payload.get("purpose") != expected_purpose:
		raise jwt.InvalidTokenError(
			f"Oczekiwano tokenu typu '{expected_purpose}'"
		)
	return payload


def decode_access_token(token: str) -> dict:
	return decode_token(token, "access")


def decode_refresh_token(token: str) -> dict:
	return decode_token(token, "refresh")


def decode_registration_token(token: str) -> dict:
	return decode_token(token, "registration")


def hash_verification_code(code: str) -> str:
	return hmac.new(
		VERIFICATION_CODE_SECRET.encode("utf-8"),
		code.encode("utf-8"),
		hashlib.sha256,
	).hexdigest()


def hash_link_token(token: str) -> str:
	return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_token(token: str) -> str:
	return hash_link_token(token)


def safe_compare(first: str, second: str) -> bool:
	return hmac.compare_digest(first, second)


def generate_license_code() -> str:
	groups = [
		"".join(secrets.choice(_LICENSE_ALPHABET) for _ in range(4))
		for _ in range(4)
	]
	return f"REMA-{'-'.join(groups)}"
