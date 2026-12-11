from sqlalchemy import ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class OrderItems(Base):
	__tablename__ = "order_items"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
	product_id: Mapped[int] = mapped_column(
		ForeignKey("licenses_products.id"), index=True
	)
	quantity: Mapped[int] = mapped_column(Integer)
	unit_price: Mapped[int] = mapped_column(Integer)

	product_name: Mapped[str] = mapped_column(
		String(255), default="", server_default=text("''")
	)
	licenses_per_unit: Mapped[int] = mapped_column(
		Integer, default=1, server_default=text("1")
	)
	line_total: Mapped[int] = mapped_column(
		Integer, default=0, server_default=text("0")
	)

	order: Mapped["Order"] = relationship(back_populates="order_items")
	products: Mapped["LicenseProduct"] = relationship()
