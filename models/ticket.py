from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class Ticket(Base):
	__tablename__ = "tickets"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	ticket_number: Mapped[str] = mapped_column(
		String(50), unique=True, index=True
	)
	user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
	subject: Mapped[str] = mapped_column(String(255))
	initial_content: Mapped[str] = mapped_column(Text)
	status: Mapped[str] = mapped_column(
		String(30), default="open", server_default=text("'open'"), index=True
	)
	priority: Mapped[str] = mapped_column(
		String(30), default="normal", server_default=text("'normal'")
	)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	updated_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True),
		default=utc_now,
		onupdate=utc_now,
		server_default=func.now(),
	)
	closed_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)

	user: Mapped["User"] = relationship(back_populates="tickets")
	messages: Mapped[list["TicketMessage"]] = relationship(
		back_populates="ticket",
		cascade="all, delete-orphan",
		order_by="TicketMessage.created_at.asc()",
	)


class TicketMessage(Base):
	__tablename__ = "ticket_messages"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	ticket_id: Mapped[int] = mapped_column(
		ForeignKey("tickets.id", ondelete="CASCADE"), index=True
	)
	author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
	author_role: Mapped[str] = mapped_column(String(20))
	content: Mapped[str] = mapped_column(Text)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)

	ticket: Mapped["Ticket"] = relationship(back_populates="messages")
	author: Mapped["User"] = relationship()
