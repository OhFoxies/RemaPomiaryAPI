from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	model_config = SettingsConfigDict(
		env_file=".env",
		env_file_encoding="utf-8",
		extra="ignore",
	)

	DATABASE_URL: str = (
		"postgresql+asyncpg://postgres:Wzium123@localhost:5432/remapomiary"
	)
	DB_ECHO: bool = False

	JWT_SECRET_KEY: str = ""
	VERIFICATION_CODE_SECRET: str = ""
	ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
	REFRESH_TOKEN_EXPIRE_DAYS: int = 30
	REGISTRATION_TOKEN_EXPIRE_MINUTES: int = 30
	LINK_TOKEN_EXPIRE_MINUTES: int = 30
	PASSWORD_RESET_EXPIRE_MINUTES: int = 30
	MAX_VERIFICATION_ATTEMPTS: int = 5

	VERIFICATION_BASE_URL: str = "http://localhost:8000"
	FRONTEND_BASE_URL: str = "http://localhost:5173"
	CORS_ORIGINS: list[str] = [
		"http://localhost:5173",
		"http://127.0.0.1:5173",
	]

	MAIL_USERNAME: str = ""
	MAIL_PASSWORD: str = ""
	MAIL_FROM: str = "noreply@remapomiary.pl"
	MAIL_PORT: int = 587
	MAIL_SERVER: str = "localhost"
	MAIL_FROM_NAME: str = "RemaPomiary"
	MAIL_STARTTLS: bool = True
	MAIL_SSL_TLS: bool = False
	MAIL_SUPPRESS_SEND: bool = False
	ADMIN_NOTIFICATION_EMAIL: str = ""

	BANK_ACCOUNT_NAME: str = "RemaPomiary Sp. z o.o."
	BANK_ACCOUNT_NUMBER: str = "PL00 0000 0000 0000 0000 0000 0000"
	BANK_NAME: str = "Bank Przykładowy S.A."
	BANK_TRANSFER_CURRENCY: str = "PLN"
	BANK_TRANSFER_INSTRUCTIONS: str = (
		"Prosimy o podanie numeru referencyjnego zamówienia w tytule przelewu."
	)

	DEFAULT_LICENSE_DURATION_DAYS: int = 365
	LICENSE_OFFLINE_REFRESH_DAYS: int = 30

	APP_APK_PATH: str = "uploads/app/RemaPomiary.apk"
	APP_APK_FILENAME: str = "RemaPomiary.apk"
	APP_VERSION: str = "1.0.0"
	APP_MIN_ANDROID: str = "Android 10 lub nowszy (wyłącznie tablet)"

	@property
	def effective_admin_email(self) -> str:
		return self.ADMIN_NOTIFICATION_EMAIL or self.MAIL_FROM


@lru_cache
def get_settings() -> Settings:
	return Settings()


settings = get_settings()
