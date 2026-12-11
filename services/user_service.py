from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from repositories.auth_repository import AuthRepository
from repositories.user_repository import UserRepository
from schemas.user_schema import AdminUserUpdate, UserCreate


class UserService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.repository = UserRepository(db)
		self.auth_repository = AuthRepository(db)

	async def create_user(self, user_data: UserCreate) -> User:
		if await self.repository.exists_by_email_or_login(
			user_data.email, user_data.login
		):
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Użytkownik o podanym emailu lub loginie już istnieje",
			)
		return await self.repository.create(user_data)

	async def get_users(
		self,
		search: str | None = None,
		role: str | None = None,
		is_active: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[User]:
		return await self.repository.get_all(
			search=search,
			role=role,
			is_active=is_active,
			skip=skip,
			limit=limit,
		)

	async def check_user(self, email: str, login: str) -> bool:
		return await self.repository.exists_by_email_or_login(email, login)

	async def get_user(self, user_id: int) -> User:
		user = await self.repository.get_full_profile(user_id)
		if not user:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono użytkownika",
			)
		return user

	async def admin_update_user(
		self, user_id: int, data: AdminUserUpdate
	) -> User:
		user = await self.repository.get_full_profile(user_id)
		if not user:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono użytkownika",
			)

		new_email = data.email if data.email is not None else user.email
		new_login = data.login if data.login is not None else user.login
		if (data.email is not None or data.login is not None) and (
			await self.repository.exists_by_email_or_login(
				new_email, new_login, exclude_user_id=user.id
			)
		):
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Podany e-mail lub login jest już zajęty",
			)

		if data.login is not None:
			user.login = data.login
		if data.email is not None:
			user.email = data.email
		if data.role is not None:
			user.role = data.role
		if data.is_active is not None:
			user.is_active = data.is_active
			if not data.is_active:
				await self.auth_repository.revoke_all_user_refresh_tokens(user.id)

		if data.company is not None and user.company is not None:
			company_updates = data.company.model_dump(exclude_none=True)
			for field, val in company_updates.items():
				setattr(user.company, field, val)

		await self.db.commit()
		return await self.get_user(user.id)

	async def delete_user(self, user_id: int) -> dict[str, str]:
		user = await self.repository.get_by_id(user_id)
		if not user:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono użytkownika",
			)
		await self.repository.delete(user)
		return {"message": "User deleted"}
