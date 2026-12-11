from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class VerifyCode(Base):
	__tablename__ = "verify_codes"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

	hashed_code: Mapped[str] = mapped_column(String(64))
	token: Mapped[str] = mapped_column(String(64), unique=True, index=True)

	registration_id: Mapped[int] = mapped_column(
		ForeignKey("pending_registrations.id"), unique=True
	)

	attempts: Mapped[int] = mapped_column(default=0)

	used_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)

	expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
	)

	pending_registration: Mapped["PendingRegistration"] = relationship(
		back_populates="verify_code"
	)
