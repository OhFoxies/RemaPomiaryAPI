from datetime import datetime

from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.discount_code import DiscountCode


class DiscountRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(self, data: dict) -> DiscountCode:
		dc = DiscountCode(**data)
		self.db.add(dc)
		await self.db.commit()
		await self.db.refresh(dc)
		return dc

	async def get_by_id(self, discount_id: int) -> DiscountCode | None:
		stmt = select(DiscountCode).where(DiscountCode.id == discount_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_code(self, code: str) -> DiscountCode | None:
		stmt = select(DiscountCode).where(
			func.upper(DiscountCode.code) == code.strip().upper()
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_all(
		self,
		is_active: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[DiscountCode]:
		stmt = select(DiscountCode).order_by(DiscountCode.id.desc())
		if is_active is not None:
			stmt = stmt.where(DiscountCode.is_active.is_(is_active))
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def reserve_usage_atomic(
		self, code: str, now: datetime
	) -> DiscountCode | None:
		normalized = code.strip().upper()
		stmt = (
			update(DiscountCode)
			.where(func.upper(DiscountCode.code) == normalized)
			.where(DiscountCode.is_active.is_(True))
			.where(DiscountCode.expiry_date > now)
			.where(DiscountCode.used_count < DiscountCode.max_usages)
			.values(used_count=DiscountCode.used_count + 1)
			.returning(DiscountCode)
		)
		result = await self.db.execute(stmt)
		return result.scalar_one_or_none()

	async def release_usage_atomic(self, discount_id: int) -> None:
		stmt = (
			update(DiscountCode)
			.where(DiscountCode.id == discount_id)
			.values(
				used_count=case(
					(DiscountCode.used_count > 0, DiscountCode.used_count - 1),
					else_=0,
				)
			)
		)
		await self.db.execute(stmt)

	async def save(self, dc: DiscountCode) -> DiscountCode:
		self.db.add(dc)
		await self.db.commit()
		await self.db.refresh(dc)
		return dc
