from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.companies import Company
from models.user import User


class CompanyRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def list_all(
		self,
		search: str | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[Company]:
		stmt = (
			select(Company)
			.options(selectinload(Company.users))
			.order_by(Company.id.asc())
		)
		if search and search.strip():
			pattern = f"%{search.strip()}%"
			stmt = stmt.where(
				or_(
					Company.company_name.ilike(pattern),
					Company.nip.ilike(pattern),
					Company.city.ilike(pattern),
				)
			)
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def get_by_id(
		self, company_id: int, with_relations: bool = False
	) -> Company | None:
		opts = [selectinload(Company.users)]
		if with_relations:
			opts = [
				selectinload(Company.users).selectinload(User.licenses),
				selectinload(Company.users).selectinload(User.orders),
			]
		stmt = select(Company).options(*opts).where(Company.id == company_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def save(self, company: Company) -> Company:
		self.db.add(company)
		await self.db.commit()
		await self.db.refresh(company)
		return company
