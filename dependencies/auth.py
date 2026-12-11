import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.database import get_db
from core.security import decode_access_token
from models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


async def get_current_user(
	token: str = Depends(oauth2_scheme),
	db: AsyncSession = Depends(get_db),
) -> User:
	try:
		payload = decode_access_token(token)
		user_id = int(payload["sub"])
	except (jwt.InvalidTokenError, KeyError, ValueError):
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Nieprawidłowy lub wygasły token",
			headers={"WWW-Authenticate": "Bearer"},
		)

	stmt = (
		select(User)
		.options(selectinload(User.company))
		.where(User.id == user_id)
	)
	user = (await db.execute(stmt)).scalar_one_or_none()

	if user is None:
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Nie znaleziono użytkownika",
			headers={"WWW-Authenticate": "Bearer"},
		)

	if not user.is_active:
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail="Konto użytkownika jest nieaktywne",
		)

	return user


async def require_admin(
	current_user: User = Depends(get_current_user),
) -> User:
	if current_user.role != "admin":
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail="Wymagane uprawnienia administratora",
		)
	return current_user
