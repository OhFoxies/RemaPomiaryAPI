from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.license_product import LicenseProduct
from repositories.product_repository import ProductRepository
from schemas.product_schema import LicenseProductCreate, LicenseProductUpdate


class ProductService:
	def __init__(self, db: AsyncSession):
		self.repo = ProductRepository(db)

	async def list_public_products(
		self, skip: int = 0, limit: int = 100
	) -> list[LicenseProduct]:
		return await self.repo.list_products(
			active_only=True, skip=skip, limit=limit
		)

	async def get_public_product(self, product_id: int) -> LicenseProduct:
		product = await self.repo.get_by_id(product_id)
		if product is None or not product.is_active:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Produkt nie istnieje lub jest niedostępny",
			)
		return product

	async def list_admin_products(
		self,
		is_active: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[LicenseProduct]:
		return await self.repo.list_products(
			active_only=is_active, skip=skip, limit=limit
		)

	async def get_admin_product(self, product_id: int) -> LicenseProduct:
		product = await self.repo.get_by_id(product_id)
		if product is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono produktu",
			)
		return product

	async def create_product(self, data: LicenseProductCreate) -> LicenseProduct:
		return await self.repo.create(data.model_dump())

	async def update_product(
		self, product_id: int, data: LicenseProductUpdate
	) -> LicenseProduct:
		product = await self.get_admin_product(product_id)
		updates = data.model_dump(exclude_none=True)
		for field, val in updates.items():
			setattr(product, field, val)
		return await self.repo.save(product)

	async def deactivate_product(self, product_id: int) -> LicenseProduct:
		product = await self.get_admin_product(product_id)
		product.is_active = False
		return await self.repo.save(product)
