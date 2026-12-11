import html

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import require_admin
from models.user import User
from repositories.email_log_repository import EmailLogRepository
from schemas.email_schema import EmailLogOut, EmailSendRequest
from services.email_service import EmailService, _wrap_html

router = APIRouter(prefix="/admin/emails", tags=["Admin - Emails"])


@router.post(
	"/send",
	response_model=EmailLogOut,
	summary="Wysłanie dowolnej wiadomości e-mail przez administratora",
)
async def send_email(
	data: EmailSendRequest,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	service = EmailService(db)
	body_html = _wrap_html(
		data.subject,
		f"<p style='font-size:15px;line-height:1.6;color:#4b5563;'>{html.escape(data.message)}</p>",
	)
	return await service.send_and_log(
		recipient=str(data.email),
		email_type="admin_manual",
		subject=data.subject,
		body_html=body_html,
	)


@router.get(
	"/logs",
	response_model=list[EmailLogOut],
	summary="Lista logów wysyłki e-maili (z filtrowaniem po statusie)",
)
async def list_email_logs(
	status_filter: str | None = Query(default=None, alias="status"),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=500),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await EmailLogRepository(db).list_logs(
		status=status_filter, skip=skip, limit=limit
	)


@router.post(
	"/logs/{log_id}/retry",
	response_model=EmailLogOut,
	summary="Ponowienie wysyłki nieudanego e-maila",
)
async def retry_email(
	log_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	log = await EmailService(db).retry_failed_log(log_id)
	if log is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail="Nie znaleziono wpisu w dzienniku e-mail",
		)
	return log
