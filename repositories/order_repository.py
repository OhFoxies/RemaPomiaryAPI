from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.order import Order


class OrderRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def get_by_id(
		self, order_id: int, with_user: bool = False
	) -> Order | None:
		opts = [selectinload(Order.order_items)]
		if with_user:
			opts.append(selectinload(Order.user))
		stmt = select(Order).options(*opts).where(Order.id == order_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_by_user(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[Order]:
		stmt = (
			select(Order)
			.options(selectinload(Order.order_items))
			.where(Order.user_id == user_id)
			.order_by(Order.date.desc(), Order.id.desc())
			.offset(skip)
			.limit(limit)
		)
		return list((await self.db.execute(stmt)).scalars().all())

	async def list_all(
		self,
		status: str | None = None,
		user_id: int | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[Order]:
		stmt = (
			select(Order)
			.options(selectinload(Order.order_items), selectinload(Order.user))
			.order_by(Order.date.desc(), Order.id.desc())
		)
		if status is not None:
			stmt = stmt.where(Order.status == status)
		if user_id is not None:
			stmt = stmt.where(Order.user_id == user_id)
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())
