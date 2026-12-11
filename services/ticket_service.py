import secrets

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import utc_now
from models.ticket import Ticket, TicketMessage
from models.user import User
from repositories.ticket_repository import TicketRepository
from schemas.ticket_schema import TicketCreate
from services.email_service import EmailService


class TicketService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.repo = TicketRepository(db)
		self.email_service = EmailService(db)

	async def create_ticket(self, user: User, data: TicketCreate) -> Ticket:
		now = utc_now()
		temp_number = f"TCK-TMP-{secrets.token_hex(4)}"
		ticket = Ticket(
			ticket_number=temp_number,
			user_id=user.id,
			subject=data.subject,
			initial_content=data.initial_content,
			status="open",
			priority=data.priority,
			created_at=now,
			updated_at=now,
		)
		self.db.add(ticket)
		await self.db.flush()
		ticket.ticket_number = f"TCK-{ticket.id:06d}"

		initial_msg = TicketMessage(
			ticket_id=ticket.id,
			author_id=user.id,
			author_role="user",
			content=data.initial_content,
			created_at=now,
		)
		self.db.add(initial_msg)
		await self.db.commit()

		created = await self.repo.get_by_id(ticket.id, with_messages=True)
		assert created is not None

		await self.email_service.send_ticket_created(
			email=user.email,
			ticket_number=created.ticket_number,
			subject_text=created.subject,
		)
		await self.email_service.send_ticket_created(
			email=settings.effective_admin_email,
			ticket_number=created.ticket_number,
			subject_text=f"{created.subject} (od: {user.email})",
		)
		return created

	async def list_user_tickets(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[Ticket]:
		return await self.repo.list_by_user(user_id, skip=skip, limit=limit)

	async def get_user_ticket(
		self, user_id: int, ticket_id: int, with_messages: bool = True
	) -> Ticket:
		ticket = await self.repo.get_by_id(ticket_id, with_messages=with_messages)
		if ticket is None or ticket.user_id != user_id:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono zgłoszenia",
			)
		return ticket

	async def get_user_ticket_messages(
		self, user_id: int, ticket_id: int
	) -> list[TicketMessage]:
		await self.get_user_ticket(user_id, ticket_id, with_messages=False)
		return await self.repo.list_messages(ticket_id)

	async def add_user_message(
		self, user: User, ticket_id: int, content: str
	) -> TicketMessage:
		ticket = await self.get_user_ticket(user.id, ticket_id, with_messages=False)
		if ticket.status == "closed":
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Nie można wysyłać wiadomości do zamkniętego zgłoszenia",
			)

		now = utc_now()
		msg = TicketMessage(
			ticket_id=ticket.id,
			author_id=user.id,
			author_role="user",
			content=content,
			created_at=now,
		)
		if ticket.status == "waiting_for_user":
			ticket.status = "open"
		ticket.updated_at = now
		self.db.add(msg)
		await self.db.commit()
		await self.db.refresh(msg)

		await self.email_service.send_ticket_new_message(
			recipient_email=settings.effective_admin_email,
			ticket_number=ticket.ticket_number,
			author_label=user.login,
			message_preview=content,
		)
		return msg

	async def close_user_ticket(self, user: User, ticket_id: int) -> Ticket:
		ticket = await self.get_user_ticket(user.id, ticket_id, with_messages=True)
		if ticket.status == "closed":
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Zgłoszenie jest już zamknięte",
			)
		now = utc_now()
		ticket.status = "closed"
		ticket.closed_at = now
		ticket.updated_at = now
		await self.db.commit()

		await self.email_service.send_ticket_status_changed(
			recipient_email=user.email,
			ticket_number=ticket.ticket_number,
			new_status="closed",
		)
		return await self.get_user_ticket(user.id, ticket_id, with_messages=True)


	async def list_admin_tickets(
		self,
		status_filter: str | None = None,
		priority: str | None = None,
		user_id: int | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[Ticket]:
		return await self.repo.list_all(
			status=status_filter,
			priority=priority,
			user_id=user_id,
			skip=skip,
			limit=limit,
		)

	async def get_admin_ticket(self, ticket_id: int) -> Ticket:
		ticket = await self.repo.get_by_id(
			ticket_id, with_messages=True, with_user=True
		)
		if ticket is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono zgłoszenia",
			)
		return ticket

	async def add_admin_message(
		self, admin: User, ticket_id: int, content: str
	) -> TicketMessage:
		ticket = await self.get_admin_ticket(ticket_id)
		if ticket.status == "closed":
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Nie można odpowiedzieć w zamkniętym zgłoszeniu (otwórz je ponownie)",
			)

		now = utc_now()
		msg = TicketMessage(
			ticket_id=ticket.id,
			author_id=admin.id,
			author_role="admin",
			content=content,
			created_at=now,
		)
		if ticket.status == "open":
			ticket.status = "waiting_for_user"
		ticket.updated_at = now
		self.db.add(msg)
		await self.db.commit()
		await self.db.refresh(msg)

		if ticket.user is not None:
			await self.email_service.send_ticket_new_message(
				recipient_email=ticket.user.email,
				ticket_number=ticket.ticket_number,
				author_label="Obsługa RemaPomiary",
				message_preview=content,
			)
		return msg

	async def update_status(self, ticket_id: int, new_status: str) -> Ticket:
		ticket = await self.get_admin_ticket(ticket_id)
		if ticket.status == new_status:
			return ticket

		now = utc_now()
		ticket.status = new_status
		ticket.updated_at = now
		ticket.closed_at = now if new_status == "closed" else None
		await self.db.commit()

		if ticket.user is not None:
			await self.email_service.send_ticket_status_changed(
				recipient_email=ticket.user.email,
				ticket_number=ticket.ticket_number,
				new_status=new_status,
			)
		return await self.get_admin_ticket(ticket_id)

	async def update_priority(self, ticket_id: int, new_priority: str) -> Ticket:
		ticket = await self.get_admin_ticket(ticket_id)
		ticket.priority = new_priority
		ticket.updated_at = utc_now()
		await self.db.commit()
		return await self.get_admin_ticket(ticket_id)

	async def close_admin_ticket(self, ticket_id: int) -> Ticket:
		ticket = await self.get_admin_ticket(ticket_id)
		if ticket.status == "closed":
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Zgłoszenie jest już zamknięte",
			)
		return await self.update_status(ticket_id, "closed")

	async def reopen_admin_ticket(self, ticket_id: int) -> Ticket:
		ticket = await self.get_admin_ticket(ticket_id)
		if ticket.status != "closed":
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Można ponownie otworzyć wyłącznie zamknięte zgłoszenie",
			)
		return await self.update_status(ticket_id, "open")
