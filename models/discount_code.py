from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from core.security import utc_now


class DiscountCode(Base):
	__tablename__ = "discount_codes"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
	max_usages: Mapped[int] = mapped_column(Integer)
	type: Mapped[str] = mapped_column(String(20))
	value: Mapped[int] = mapped_column(Integer)
	creation_date: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	expiry_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))

	used_count: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)
	is_active: Mapped[bool] = mapped_column(
		Boolean, default=True, server_default=text("true")
	)

	orders: Mapped[list["Order"]] = relationship(back_populates="discount_code")
