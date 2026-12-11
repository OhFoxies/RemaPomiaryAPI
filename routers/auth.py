from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user
from models.user import User
from schemas.auth_schema import (
	ChangePasswordRequest,
	LoginRequest,
	LogoutRequest,
	PasswordResetConfirmRequest,
	PasswordResetRequest,
	RefreshTokenRequest,
	TokenPairResponse,
)
from schemas.user_schema import (
	UserProfileUpdate,
	UserResponse,
)
from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])


@router.post(
	"/token",
	response_model=TokenPairResponse,
	summary="Logowanie formularzem OAuth2 (dla Swagger UI Authorize)",
)
async def oauth2_token(
	form_data: OAuth2PasswordRequestForm = Depends(),
	db: AsyncSession = Depends(get_db),
):
	return await AuthService(db).login(form_data.username, form_data.password)


@router.post(
	"/login",
	response_model=TokenPairResponse,
	summary="Logowanie loginem lub e-mailem (zwraca access_token i refresh_token)",
)
async def login(
	body: LoginRequest,
	db: AsyncSession = Depends(get_db),
):
	return await AuthService(db).login(body.identifier, body.password)


@router.post(
	"/refresh",
	response_model=TokenPairResponse,
	summary="Odświeżenie sesji i rotacja refresh tokenu",
)
async def refresh_session(
	body: RefreshTokenRequest,
	db: AsyncSession = Depends(get_db),
):
	return await AuthService(db).refresh(body.refresh_token)


@router.post(
	"/logout",
	status_code=status.HTTP_200_OK,
	summary="Wylogowanie (unieważnienie refresh tokenu)",
)
async def logout(
	body: LogoutRequest,
	db: AsyncSession = Depends(get_db),
):
	await AuthService(db).logout(body.refresh_token)
	return {"message": "Wylogowano pomyślnie"}


@router.post(
	"/logout-all",
	status_code=status.HTTP_200_OK,
	summary="Wylogowanie ze wszystkich aktywnych sesji użytkownika",
)
async def logout_all(
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	await AuthService(db).logout_all(current_user.id)
	return {"message": "Wszystkie sesje zostały zakończone"}


@router.get(
	"/me",
	response_model=UserResponse,
	summary="Pobranie danych aktualnie zalogowanego użytkownika",
)
async def get_me(
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await AuthService(db).get_profile(current_user.id)


@router.patch(
	"/me",
	response_model=UserResponse,
	summary="Edycja danych konta zalogowanego użytkownika",
)
async def update_me(
	body: UserProfileUpdate,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await AuthService(db).update_profile(current_user, body)


@router.post(
	"/change-password",
	summary="Zmiana hasła aktualnie zalogowanego użytkownika",
)
async def change_password(
	body: ChangePasswordRequest,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	await AuthService(db).change_password(current_user, body)
	return {"message": "Hasło zostało zmienione"}


@router.post(
	"/password-reset/request",
	summary="Wysłanie linku/tokenu do resetu hasła",
)
async def request_password_reset(
	body: PasswordResetRequest,
	db: AsyncSession = Depends(get_db),
):
	await AuthService(db).request_password_reset(str(body.email))
	return {
		"message": "Jeśli konto istnieje, wysłano instrukcję resetu hasła na adres e-mail."
	}


@router.post(
	"/password-reset/confirm",
	summary="Ustawienie nowego hasła na podstawie tokenu resetującego",
)
async def confirm_password_reset(
	body: PasswordResetConfirmRequest,
	db: AsyncSession = Depends(get_db),
):
	await AuthService(db).confirm_password_reset(body.token, body.new_password)
	return {"message": "Hasło zostało zresetowane"}
