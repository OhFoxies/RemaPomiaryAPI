from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class Company(Base):
	__tablename__ = "companies"

	id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
	company_name: Mapped[str] = mapped_column(String(255))
	nip: Mapped[str] = mapped_column(String(255), index=True)
	street: Mapped[str] = mapped_column(String(255))
	city: Mapped[str] = mapped_column(String(255))
	postal_code: Mapped[str] = mapped_column(String(255))

	users: Mapped[list["User"]] = relationship(back_populates="company")
