from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class License(Base):
	__tablename__ = "licenses"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
	expiry_date: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)
	is_activated: Mapped[bool] = mapped_column(
		Boolean, default=False, server_default=text("false")
	)
	device: Mapped[str | None] = mapped_column(String(255), nullable=True)
	license_code: Mapped[str] = mapped_column(String(255), unique=True, index=True)

	order_id: Mapped[int | None] = mapped_column(
		ForeignKey("orders.id"), nullable=True, index=True
	)
	product_id: Mapped[int | None] = mapped_column(
		ForeignKey("licenses_products.id"), nullable=True
	)
	is_revoked: Mapped[bool] = mapped_column(
		Boolean, default=False, server_default=text("false")
	)
	created_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	activated_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	last_refreshed_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)

	user: Mapped["User"] = relationship(back_populates="licenses")
	order: Mapped["Order | None"] = relationship(back_populates="licenses")
	product: Mapped["LicenseProduct | None"] = relationship()
	audit_logs: Mapped[list["LicenseAuditLog"]] = relationship(
		back_populates="license",
		cascade="all, delete-orphan",
		order_by="LicenseAuditLog.created_at.desc()",
	)
