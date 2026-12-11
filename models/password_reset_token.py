from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class PasswordResetToken(Base):
	__tablename__ = "password_reset_tokens"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	user_id: Mapped[int] = mapped_column(
		ForeignKey("users.id", ondelete="CASCADE"), index=True
	)
	token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
	expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
	used_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)

	user: Mapped["User"] = relationship(back_populates="password_reset_tokens")
