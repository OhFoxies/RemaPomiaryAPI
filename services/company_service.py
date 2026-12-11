from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.companies import Company
from repositories.company_repository import CompanyRepository
from schemas.company_schema import AdminCompanyDetailOut, AdminCompanyOut
from schemas.user_schema import CompanyUpdate, LicenseSummaryOut, OrderSummaryOut


class CompanyService:
	def __init__(self, db: AsyncSession):
		self.repo = CompanyRepository(db)

	async def list_companies(
		self,
		search: str | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[AdminCompanyOut]:
		companies = await self.repo.list_all(
			search=search, skip=skip, limit=limit
		)
		return [AdminCompanyOut.model_validate(c) for c in companies]

	async def get_company_detail(
		self, company_id: int
	) -> AdminCompanyDetailOut:
		company = await self.repo.get_by_id(company_id, with_relations=True)
		if company is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono firmy",
			)
		return self._serialize_detail(company)

	async def update_company(
		self, company_id: int, data: CompanyUpdate
	) -> AdminCompanyDetailOut:
		company = await self.repo.get_by_id(company_id, with_relations=False)
		if company is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono firmy",
			)

		updates = data.model_dump(exclude_none=True)
		for field, val in updates.items():
			setattr(company, field, val)
		await self.repo.save(company)
		return await self.get_company_detail(company_id)

	@staticmethod
	def _serialize_detail(company: Company) -> AdminCompanyDetailOut:
		licenses = []
		orders = []
		for user in company.users:
			licenses.extend(
				LicenseSummaryOut.model_validate(lic) for lic in user.licenses
			)
			orders.extend(
				OrderSummaryOut.model_validate(order) for order in user.orders
			)
		base = AdminCompanyOut.model_validate(company)
		return AdminCompanyDetailOut(
			**base.model_dump(),
			licenses=licenses,
			orders=orders,
		)
