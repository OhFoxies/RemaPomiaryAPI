from sqlalchemy import Boolean, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class PendingRegistration(Base):
	__tablename__ = "pending_registrations"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

	login: Mapped[str] = mapped_column(String(255))
	email: Mapped[str] = mapped_column(String(255))
	password: Mapped[str] = mapped_column(String(255))
	role: Mapped[str] = mapped_column(String(50))

	company_name: Mapped[str] = mapped_column(String(255))
	nip: Mapped[str] = mapped_column(String(255))
	street: Mapped[str] = mapped_column(String(255))
	city: Mapped[str] = mapped_column(String(255))
	postal_code: Mapped[str] = mapped_column(String(255))
	terms_accepted: Mapped[bool] = mapped_column(
		Boolean, default=False, server_default=text("false")
	)
	license_agreement_accepted: Mapped[bool] = mapped_column(
		Boolean, default=False, server_default=text("false")
	)

	verify_code: Mapped["VerifyCode | None"] = relationship(
		back_populates="pending_registration",
		uselist=False,
		cascade="all, delete-orphan",
	)
