from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies.auth import require_admin
from models.user import User
from schemas.news_schema import NewsCreate, NewsOut, NewsUpdate
from services.news_service import NewsService

router = APIRouter(tags=["News"])


@router.get(
	"/news",
	response_model=list[NewsOut],
	summary="Lista opublikowanych aktualności (publiczna)",
)
async def list_published_news(
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).list_published(skip=skip, limit=limit)


@router.get(
	"/news/{news_id}",
	response_model=NewsOut,
	summary="Szczegóły opublikowanej aktualności (publiczne)",
)
async def get_published_news(
	news_id: int,
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).get_published(news_id)


@router.get(
	"/admin/news",
	response_model=list[NewsOut],
	tags=["Admin - News"],
	summary="Lista wszystkich aktualności (admin)",
)
async def admin_list_news(
	is_published: bool | None = Query(default=None),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=100, ge=1, le=200),
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).list_all(
		is_published=is_published, skip=skip, limit=limit
	)


@router.post(
	"/admin/news",
	response_model=NewsOut,
	status_code=status.HTTP_201_CREATED,
	tags=["Admin - News"],
	summary="Dodanie nowej aktualności (admin)",
)
async def admin_create_news(
	body: NewsCreate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).create_news(body)


@router.get(
	"/admin/news/{news_id}",
	response_model=NewsOut,
	tags=["Admin - News"],
	summary="Szczegóły aktualności wraz z wersjami roboczymi (admin)",
)
async def admin_get_news(
	news_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).get_admin_news(news_id)


@router.patch(
	"/admin/news/{news_id}",
	response_model=NewsOut,
	tags=["Admin - News"],
	summary="Edycja aktualności (admin)",
)
async def admin_update_news(
	news_id: int,
	body: NewsUpdate,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).update_news(news_id, body)


@router.post(
	"/admin/news/{news_id}/publish",
	response_model=NewsOut,
	tags=["Admin - News"],
	summary="Publikacja aktualności (admin)",
)
async def admin_publish_news(
	news_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).set_published(news_id, True)


@router.post(
	"/admin/news/{news_id}/unpublish",
	response_model=NewsOut,
	tags=["Admin - News"],
	summary="Ukrycie aktualności (admin)",
)
async def admin_unpublish_news(
	news_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).set_published(news_id, False)


@router.delete(
	"/admin/news/{news_id}",
	tags=["Admin - News"],
	summary="Usunięcie aktualności (admin)",
)
async def admin_delete_news(
	news_id: int,
	_admin: User = Depends(require_admin),
	db: AsyncSession = Depends(get_db),
):
	return await NewsService(db).delete_news(news_id)
