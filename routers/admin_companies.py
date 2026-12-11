import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import require_admin
from models.user import User
from schemas.company_schema import AdminCompanyDetailOut, AdminCompanyOut
from schemas.user_schema import CompanyUpdate
from services.company_service import CompanyService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/companies", tags=["Admin - Companies"])


@router.get(
	"",
	response_model=list[AdminCompanyOut],
	summary="Lista i wyszukiwanie firm wraz z przypisanymi użytkownikami (admin)",
)
async def admin_list_companies(
	search: str | None = Query(default=None, description="Szukaj po nazwie firmy, NIP lub mieście"),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=500),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await CompanyService(db).list_companies(
		search=search, skip=skip, limit=limit
	)


@router.get(
	"/{company_id}",
	response_model=AdminCompanyDetailOut,
	summary="Szczegóły firmy z przypisanymi użytkownikami, licencjami i zamówieniami (admin)",
)
async def admin_get_company(
	company_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await CompanyService(db).get_company_detail(company_id)


@router.patch(
	"/{company_id}",
	response_model=AdminCompanyDetailOut,
	summary="Edycja danych firmy (admin)",
)
async def admin_update_company(
	company_id: int,
	body: CompanyUpdate,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	updated = await CompanyService(db).update_company(company_id, body)
	logger.info("Admin #%s updated company #%s", admin.id, company_id)
	return updated
