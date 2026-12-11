from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.config import settings
from core.database import Base
from core.security import utc_now


class Order(Base):
	__tablename__ = "orders"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
	status: Mapped[str] = mapped_column(String(255), index=True)
	date: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=utc_now, server_default=func.now()
	)
	order_total: Mapped[int] = mapped_column(Integer)

	subtotal_amount: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)
	discount_amount: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)
	total_licenses: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)
	discount_code_id: Mapped[int | None] = mapped_column(
		ForeignKey("discount_codes.id"), nullable=True
	)
	discount_code_snapshot: Mapped[str | None] = mapped_column(
		String(64), nullable=True
	)
	transfer_reference: Mapped[str | None] = mapped_column(
		String(100), nullable=True, unique=True
	)
	admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)

	approved_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	paid_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	licenses_granted_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	rejected_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	cancelled_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True
	)
	terms_accepted_at: Mapped[datetime | None] = mapped_column(
		DateTime(timezone=True), nullable=True, default=None
	)

	user: Mapped["User"] = relationship(back_populates="orders")
	order_items: Mapped[list["OrderItems"]] = relationship(
		back_populates="order",
		cascade="all, delete-orphan",
	)
	discount_code: Mapped["DiscountCode | None"] = relationship(
		back_populates="orders"
	)
	licenses: Mapped[list["License"]] = relationship(back_populates="order")

	@property
	def transfer_details(self) -> dict | None:
		if self.status not in {"pending", "approved", "paid"}:
			return None
		return {
			"account_name": settings.BANK_ACCOUNT_NAME,
			"account_number": settings.BANK_ACCOUNT_NUMBER,
			"bank_name": settings.BANK_NAME,
			"currency": settings.BANK_TRANSFER_CURRENCY,
			"amount": self.order_total,
			"transfer_reference": self.transfer_reference or f"REMA-{self.id:06d}",
			"instructions": settings.BANK_TRANSFER_INSTRUCTIONS,
		}
