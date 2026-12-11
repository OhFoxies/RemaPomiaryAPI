from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.database import get_db
from schemas.registration_schema import (
	RegistrationCreate,
	RegistrationResponse,
	VerificationResponse,
)
from schemas.verify_code_schema import VerifyCodeRequest
from services.registration_service import RegistrationService

router = APIRouter(prefix="/registration", tags=["Registration"])


@router.post(
	"/createAccount",
	response_model=RegistrationResponse,
	status_code=201,
	summary="Rozpoczęcie rejestracji i wysłanie e-maila aktywacyjnego",
)
async def create_account(
	registration_data: RegistrationCreate,
	db: AsyncSession = Depends(get_db),
):
	service = RegistrationService(db)
	_, _, registration_token = await service.create_account(registration_data)
	return service.build_registration_response(registration_token)


@router.get(
	"/verify/{link_token}",
	response_model=VerificationResponse,
	summary="Aktywacja konta linkiem z e-maila",
)
async def verify_by_link(
	link_token: str,
	request: Request,
	db: AsyncSession = Depends(get_db),
):
	accept = request.headers.get("accept", "")
	if "text/html" in accept and "application/json" not in accept:
		return RedirectResponse(
			url=f"{settings.FRONTEND_BASE_URL}/registration/verify/{link_token}",
			status_code=307,
		)
	return await RegistrationService(db).verify_by_link(link_token)


@router.post(
	"/verify-code",
	response_model=VerificationResponse,
	summary="Aktywacja konta 6-cyfrowym kodem z e-maila",
)
async def verify_by_code(
	body: VerifyCodeRequest,
	db: AsyncSession = Depends(get_db),
):
	return await RegistrationService(db).verify_by_code(body.token, body.code)
