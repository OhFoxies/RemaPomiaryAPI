from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.news import News


class NewsRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(self, data: dict) -> News:
		item = News(**data)
		self.db.add(item)
		await self.db.commit()
		await self.db.refresh(item)
		return item

	async def get_by_id(self, news_id: int) -> News | None:
		stmt = select(News).where(News.id == news_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_news(
		self,
		published_only: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[News]:
		stmt = select(News)
		if published_only is True:
			stmt = stmt.where(News.is_published.is_(True)).order_by(
				News.published_at.desc(), News.id.desc()
			)
		elif published_only is False:
			stmt = stmt.where(News.is_published.is_(False)).order_by(
				News.created_at.desc(), News.id.desc()
			)
		else:
			stmt = stmt.order_by(News.created_at.desc(), News.id.desc())
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def save(self, item: News) -> News:
		self.db.add(item)
		await self.db.commit()
		await self.db.refresh(item)
		return item

	async def delete(self, item: News) -> None:
		await self.db.delete(item)
		await self.db.commit()
