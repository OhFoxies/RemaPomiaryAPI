from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.ticket import Ticket, TicketMessage


class TicketRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def get_by_id(
		self,
		ticket_id: int,
		with_messages: bool = False,
		with_user: bool = False,
	) -> Ticket | None:
		opts = []
		if with_messages:
			opts.append(selectinload(Ticket.messages))
		if with_user:
			opts.append(selectinload(Ticket.user))
		stmt = select(Ticket).options(*opts).where(Ticket.id == ticket_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_by_user(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[Ticket]:
		stmt = (
			select(Ticket)
			.where(Ticket.user_id == user_id)
			.order_by(Ticket.updated_at.desc(), Ticket.id.desc())
			.offset(skip)
			.limit(limit)
		)
		return list((await self.db.execute(stmt)).scalars().all())

	async def list_all(
		self,
		status: str | None = None,
		priority: str | None = None,
		user_id: int | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[Ticket]:
		stmt = select(Ticket).order_by(Ticket.updated_at.desc(), Ticket.id.desc())
		if status is not None:
			stmt = stmt.where(Ticket.status == status)
		if priority is not None:
			stmt = stmt.where(Ticket.priority == priority)
		if user_id is not None:
			stmt = stmt.where(Ticket.user_id == user_id)
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def list_messages(self, ticket_id: int) -> list[TicketMessage]:
		stmt = (
			select(TicketMessage)
			.where(TicketMessage.ticket_id == ticket_id)
			.order_by(TicketMessage.created_at.asc(), TicketMessage.id.asc())
		)
		return list((await self.db.execute(stmt)).scalars().all())
