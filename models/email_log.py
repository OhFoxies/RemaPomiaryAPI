from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base
from core.security import utc_now


class EmailLog(Base):
	__tablename__ = "email_logs"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	recipient: Mapped[str] = mapped_column(String(255), index=True)
	email_type: Mapped[str] = mapped_column(String(100), index=True)
	subject: Mapped[str] = mapped_column(String(255))
	body_html: Mapped[str] = mapped_column(Text)
	status: Mapped[str] = mapped_column(
		String(30), default="pending", server_default=text("'pending'"), index=True
	)
	error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
	attempts: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	sent_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
