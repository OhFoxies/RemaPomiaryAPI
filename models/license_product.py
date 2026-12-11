from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base
from core.security import utc_now


class LicenseProduct(Base):
	__tablename__ = "licenses_products"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	name: Mapped[str] = mapped_column(String(255))
	price: Mapped[int] = mapped_column(Integer)
	description: Mapped[str] = mapped_column(Text)
	amount_of_licenses: Mapped[int] = mapped_column(Integer)
	is_active: Mapped[bool] = mapped_column(
		Boolean, default=True, server_default=text("true")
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
