from fastapi_mail import ConnectionConfig
from pydantic import SecretStr

from core.config import settings


def build_mail_config() -> ConnectionConfig:
	return ConnectionConfig(
		MAIL_USERNAME=settings.MAIL_USERNAME,
		MAIL_PASSWORD=SecretStr(settings.MAIL_PASSWORD),
		MAIL_FROM=settings.MAIL_FROM,
		MAIL_PORT=settings.MAIL_PORT,
		MAIL_SERVER=settings.MAIL_SERVER,
		MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
		MAIL_STARTTLS=settings.MAIL_STARTTLS,
		MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
		USE_CREDENTIALS=bool(settings.MAIL_USERNAME and settings.MAIL_PASSWORD),
		VALIDATE_CERTS=True,
		SUPPRESS_SEND=1 if settings.MAIL_SUPPRESS_SEND else 0,
	)


conf = build_mail_config()
