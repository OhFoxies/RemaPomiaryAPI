from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base
from core.security import utc_now


class News(Base):
	__tablename__ = "news"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	title: Mapped[str] = mapped_column(String(255))
	content: Mapped[str] = mapped_column(Text)
	is_published: Mapped[bool] = mapped_column(
		Boolean, default=False, server_default=text("false"), index=True
	)
	published_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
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
