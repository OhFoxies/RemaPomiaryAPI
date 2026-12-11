from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.companies import Company
from models.user import User
from schemas.user_schema import UserCreate


class UserRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(self, user_data: UserCreate) -> User:
		user = User(**user_data.model_dump())
		self.db.add(user)
		await self.db.commit()
		await self.db.refresh(user)
		return user

	async def get_all(
		self,
		search: str | None = None,
		role: str | None = None,
		is_active: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[User]:
		stmt = (
			select(User)
			.join(Company)
			.options(selectinload(User.company))
			.order_by(User.id.asc())
		)
		if search and search.strip():
			pattern = f"%{search.strip()}%"
			stmt = stmt.where(
				or_(
					User.login.ilike(pattern),
					User.email.ilike(pattern),
					Company.company_name.ilike(pattern),
					Company.nip.ilike(pattern),
				)
			)
		if role is not None:
			stmt = stmt.where(User.role == role)
		if is_active is not None:
			stmt = stmt.where(User.is_active.is_(is_active))
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def get_by_id(self, user_id: int) -> User | None:
		stmt = (
			select(User)
			.options(selectinload(User.company))
			.where(User.id == user_id)
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_full_profile(self, user_id: int) -> User | None:
		stmt = (
			select(User)
			.options(
				selectinload(User.company),
				selectinload(User.licenses),
				selectinload(User.orders),
			)
			.where(User.id == user_id)
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_email(self, email: str) -> User | None:
		stmt = (
			select(User)
			.options(selectinload(User.company))
			.where(func.lower(User.email) == email.strip().lower())
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def get_by_login_or_email(self, identifier: str) -> User | None:
		normalized = identifier.strip()
		stmt = (
			select(User)
			.options(selectinload(User.company))
			.where(
				or_(
					func.lower(User.email) == normalized.lower(),
					User.login == normalized,
				)
			)
		)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def exists_by_email_or_login(
		self,
		email: str,
		login: str,
		exclude_user_id: int | None = None,
	) -> bool:
		stmt = select(User.id).where(
			or_(
				func.lower(User.email) == email.strip().lower(),
				User.login == login.strip(),
			)
		)
		if exclude_user_id is not None:
			stmt = stmt.where(User.id != exclude_user_id)
		return (await self.db.execute(stmt)).scalar_one_or_none() is not None

	async def get_company_by_id(self, company_id: int) -> Company | None:
		stmt = select(Company).where(Company.id == company_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def save(self, entity: User | Company) -> User | Company:
		self.db.add(entity)
		await self.db.commit()
		await self.db.refresh(entity)
		return entity

	async def delete(self, user: User) -> None:
		await self.db.delete(user)
		await self.db.commit()
