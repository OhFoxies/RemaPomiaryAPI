from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from core.config import settings
from dependencies.auth import get_current_user
from models.user import User

router = APIRouter(prefix="/app", tags=["App Download"])


class AppDownloadInfoOut(BaseModel):
	available: bool
	filename: str
	file_size_bytes: int | None = None
	version: str
	min_android: str
	updated_at: datetime | None = None


def _resolve_apk_path() -> Path:
	path = Path(settings.APP_APK_PATH)
	if not path.is_absolute():
		base_dir = Path(__file__).resolve().parent.parent
		path = base_dir / path
	return path


@router.get(
	"/download/info",
	response_model=AppDownloadInfoOut,
	summary="Informacje o pliku instalacyjnym aplikacji RemaPomiary",
)
async def get_app_download_info(
	_current_user: User = Depends(get_current_user),
):
	apk_path = _resolve_apk_path()
	if apk_path.is_file():
		stat = apk_path.stat()
		return AppDownloadInfoOut(
			available=True,
			filename=settings.APP_APK_FILENAME,
			file_size_bytes=stat.st_size,
			version=settings.APP_VERSION,
			min_android=settings.APP_MIN_ANDROID,
			updated_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
		)
	return AppDownloadInfoOut(
		available=False,
		filename=settings.APP_APK_FILENAME,
		file_size_bytes=None,
		version=settings.APP_VERSION,
		min_android=settings.APP_MIN_ANDROID,
		updated_at=None,
	)


@router.get(
	"/download",
	summary="Pobranie pliku instalacyjnego APK z serwera (wymaga zalogowania)",
)
async def download_app_apk(
	_current_user: User = Depends(get_current_user),
):
	apk_path = _resolve_apk_path()
	if not apk_path.is_file():
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail="Plik instalacyjny aplikacji (.apk) nie został jeszcze umieszczony na serwerze.",
		)
	return FileResponse(
		path=apk_path,
		media_type="application/vnd.android.package-archive",
		filename=settings.APP_APK_FILENAME,
	)
