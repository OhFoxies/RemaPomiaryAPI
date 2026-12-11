from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import to_utc, utc_now
from models.news import News
from repositories.news_repository import NewsRepository
from schemas.news_schema import NewsCreate, NewsUpdate


class NewsService:
	def __init__(self, db: AsyncSession):
		self.repo = NewsRepository(db)

	async def list_published(
		self, skip: int = 0, limit: int = 100
	) -> list[News]:
		return await self.repo.list_news(
			published_only=True, skip=skip, limit=limit
		)

	async def get_published(self, news_id: int) -> News:
		item = await self.repo.get_by_id(news_id)
		if item is None or not item.is_published:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Aktualność nie istnieje lub nie jest opublikowana",
			)
		return item

	async def list_all(
		self,
		is_published: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[News]:
		return await self.repo.list_news(
			published_only=is_published, skip=skip, limit=limit
		)

	async def get_admin_news(self, news_id: int) -> News:
		item = await self.repo.get_by_id(news_id)
		if item is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono aktualności",
			)
		return item

	async def create_news(self, data: NewsCreate) -> News:
		payload = data.model_dump()
		if data.published_at is not None:
			payload["published_at"] = to_utc(data.published_at)
		elif data.is_published:
			payload["published_at"] = utc_now()
		return await self.repo.create(payload)

	async def update_news(self, news_id: int, data: NewsUpdate) -> News:
		item = await self.get_admin_news(news_id)
		updates = data.model_dump(exclude_none=True)

		if "published_at" in updates:
			updates["published_at"] = to_utc(updates["published_at"])
		elif "is_published" in updates:
			if updates["is_published"] and item.published_at is None:
				item.published_at = utc_now()
			elif not updates["is_published"]:
				item.published_at = None

		for field, val in updates.items():
			setattr(item, field, val)
		item.updated_at = utc_now()
		return await self.repo.save(item)

	async def set_published(self, news_id: int, published: bool) -> News:
		item = await self.get_admin_news(news_id)
		item.is_published = published
		item.published_at = (item.published_at or utc_now()) if published else None
		item.updated_at = utc_now()
		return await self.repo.save(item)

	async def delete_news(self, news_id: int) -> dict[str, str]:
		item = await self.get_admin_news(news_id)
		await self.repo.delete(item)
		return {"message": "Wpis aktualności został usunięty"}
