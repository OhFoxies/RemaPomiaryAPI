from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class User(Base):
	__tablename__ = "users"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	login: Mapped[str] = mapped_column(String(255), unique=True)
	email: Mapped[str] = mapped_column(String(255), unique=True)
	password: Mapped[str] = mapped_column(String(255))
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
	role: Mapped[str] = mapped_column(
		String(50), default="user", server_default=text("'user'")
	)
	is_active: Mapped[bool] = mapped_column(
		Boolean, default=True, server_default=text("true")
	)
	terms_accepted_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)
	license_agreement_accepted_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)

	licenses: Mapped[list["License"]] = relationship(back_populates="user")
	company: Mapped["Company"] = relationship(back_populates="users")
	orders: Mapped[list["Order"]] = relationship(back_populates="user")
	refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
		back_populates="user", cascade="all, delete-orphan"
	)
	password_reset_tokens: Mapped[list["PasswordResetToken"]] = relationship(
		back_populates="user", cascade="all, delete-orphan"
	)
	tickets: Mapped[list["Ticket"]] = relationship(back_populates="user")
