from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.license_product import LicenseProduct


class ProductRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(self, data: dict) -> LicenseProduct:
		product = LicenseProduct(**data)
		self.db.add(product)
		await self.db.commit()
		await self.db.refresh(product)
		return product

	async def get_by_id(self, product_id: int) -> LicenseProduct | None:
		stmt = select(LicenseProduct).where(LicenseProduct.id == product_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_ids(self, product_ids: list[int]) -> list[LicenseProduct]:
		if not product_ids:
			return []
		stmt = select(LicenseProduct).where(LicenseProduct.id.in_(product_ids))
		return list((await self.db.execute(stmt)).scalars().all())

	async def list_products(
		self,
		active_only: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[LicenseProduct]:
		stmt = select(LicenseProduct).order_by(LicenseProduct.id.asc())
		if active_only is True:
			stmt = stmt.where(LicenseProduct.is_active.is_(True))
		elif active_only is False:
			stmt = stmt.where(LicenseProduct.is_active.is_(False))
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def save(self, product: LicenseProduct) -> LicenseProduct:
		self.db.add(product)
		await self.db.commit()
		await self.db.refresh(product)
		return product
