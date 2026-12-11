from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import get_current_user, require_admin
from models.user import User
from schemas.ticket_schema import (
	TicketCreate,
	TicketDetailOut,
	TicketMessageCreate,
	TicketMessageOut,
	TicketOut,
	TicketPriorityUpdate,
	TicketStatusUpdate,
)
from services.ticket_service import TicketService

router = APIRouter(tags=["Tickets"])


@router.post(
	"/tickets",
	response_model=TicketDetailOut,
	status_code=status.HTTP_201_CREATED,
	summary="Utworzenie nowego ticketu wsparcia",
)
async def create_ticket(
	body: TicketCreate,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).create_ticket(current_user, body)


@router.get(
	"/tickets",
	response_model=list[TicketOut],
	summary="Lista własnych ticketów zalogowanego użytkownika",
)
async def list_my_tickets(
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).list_user_tickets(
		current_user.id, skip=skip, limit=limit
	)


@router.get(
	"/tickets/{ticket_id}",
	response_model=TicketDetailOut,
	summary="Szczegóły własnego ticketu wraz z historią wiadomości",
)
async def get_my_ticket(
	ticket_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).get_user_ticket(current_user.id, ticket_id)


@router.get(
	"/tickets/{ticket_id}/messages",
	response_model=list[TicketMessageOut],
	summary="Historia wiadomości własnego ticketu",
)
async def list_my_ticket_messages(
	ticket_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).get_user_ticket_messages(
		current_user.id, ticket_id
	)


@router.post(
	"/tickets/{ticket_id}/messages",
	response_model=TicketMessageOut,
	status_code=status.HTTP_201_CREATED,
	summary="Wysłanie wiadomości we własnym tickecie",
)
async def post_my_ticket_message(
	ticket_id: int,
	body: TicketMessageCreate,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).add_user_message(
		current_user, ticket_id, body.content
	)


@router.post(
	"/tickets/{ticket_id}/close",
	response_model=TicketDetailOut,
	summary="Zamknięcie własnego ticketu",
)
async def close_my_ticket(
	ticket_id: int,
	current_user: User = Depends(get_current_user),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).close_user_ticket(current_user, ticket_id)


@router.get(
	"/admin/tickets",
	response_model=list[TicketOut],
	tags=["Admin - Tickets"],
	summary="Lista wszystkich ticketów z filtrowaniem (admin)",
)
async def admin_list_tickets(
	status_filter: str | None = Query(default=None, alias="status"),
	priority: str | None = Query(default=None),
	user_id: int | None = Query(default=None, gt=0),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).list_admin_tickets(
		status_filter=status_filter,
		priority=priority,
		user_id=user_id,
		skip=skip,
		limit=limit,
	)


@router.get(
	"/admin/tickets/{ticket_id}",
	response_model=TicketDetailOut,
	tags=["Admin - Tickets"],
	summary="Szczegóły ticketu wraz z wiadomościami (admin)",
)
async def admin_get_ticket(
	ticket_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).get_admin_ticket(ticket_id)


@router.post(
	"/admin/tickets/{ticket_id}/messages",
	response_model=TicketMessageOut,
	status_code=status.HTTP_201_CREATED,
	tags=["Admin - Tickets"],
	summary="Odpowiedź administratora w tickecie",
)
async def admin_reply_ticket(
	ticket_id: int,
	body: TicketMessageCreate,
	admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).add_admin_message(
		admin, ticket_id, body.content
	)


@router.patch(
	"/admin/tickets/{ticket_id}/status",
	response_model=TicketDetailOut,
	tags=["Admin - Tickets"],
	summary="Zmiana statusu ticketu (admin)",
)
async def admin_update_ticket_status(
	ticket_id: int,
	body: TicketStatusUpdate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).update_status(ticket_id, body.status)


@router.patch(
	"/admin/tickets/{ticket_id}/priority",
	response_model=TicketDetailOut,
	tags=["Admin - Tickets"],
	summary="Zmiana priorytetu ticketu (admin)",
)
async def admin_update_ticket_priority(
	ticket_id: int,
	body: TicketPriorityUpdate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).update_priority(ticket_id, body.priority)


@router.post(
	"/admin/tickets/{ticket_id}/close",
	response_model=TicketDetailOut,
	tags=["Admin - Tickets"],
	summary="Zamknięcie ticketu (admin)",
)
async def admin_close_ticket(
	ticket_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).close_admin_ticket(ticket_id)


@router.post(
	"/admin/tickets/{ticket_id}/reopen",
	response_model=TicketDetailOut,
	tags=["Admin - Tickets"],
	summary="Ponowne otwarcie zamkniętego ticketu (admin)",
)
async def admin_reopen_ticket(
	ticket_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await TicketService(db).reopen_admin_ticket(ticket_id)
