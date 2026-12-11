from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class LicenseAuditLog(Base):
	__tablename__ = "license_audit_logs"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	license_id: Mapped[int] = mapped_column(
		ForeignKey("licenses.id", ondelete="CASCADE"), index=True
	)
	actor_user_id: Mapped[int | None] = mapped_column(
		ForeignKey("users.id", ondelete="SET NULL"), nullable=True
	)
	action: Mapped[str] = mapped_column(String(50), index=True)
	previous_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
	new_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
	details: Mapped[str | None] = mapped_column(Text, nullable=True)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)

	license: Mapped["License"] = relationship(back_populates="audit_logs")
	actor: Mapped["User | None"] = relationship()
