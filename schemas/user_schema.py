from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from schemas.registration_schema import normalize_nip, normalize_postal_code


class CompanyOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	company_name: str
	nip: str
	street: str
	city: str
	postal_code: str


class CompanyUpdate(BaseModel):
	company_name: str | None = Field(default=None, min_length=2, max_length=255)
	nip: str | None = Field(default=None, min_length=10, max_length=20)
	street: str | None = Field(default=None, min_length=2, max_length=255)
	city: str | None = Field(default=None, min_length=2, max_length=255)
	postal_code: str | None = Field(default=None, min_length=6, max_length=10)

	@field_validator("company_name", "street", "city")
	@classmethod
	def strip_optional_text(cls, v: str | None) -> str | None:
		if v is None:
			return None
		stripped = v.strip()
		if not stripped:
			raise ValueError("Pole nie może być puste")
		return stripped

	@field_validator("nip")
	@classmethod
	def validate_optional_nip(cls, v: str | None) -> str | None:
		if v is None:
			return None
		return normalize_nip(v)

	@field_validator("postal_code")
	@classmethod
	def validate_optional_postal(cls, v: str | None) -> str | None:
		if v is None:
			return None
		return normalize_postal_code(v)


class LicenseSummaryOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	license_code: str
	expiry_date: datetime | None = None
	is_activated: bool
	is_revoked: bool
	device: str | None = None


class OrderSummaryOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	status: str
	date: datetime
	order_total: int
	total_licenses: int


class UserOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	login: str
	email: str
	role: str
	is_active: bool
	created_at: datetime
	company_id: int
	company: CompanyOut


class UserResponse(BaseModel):

	model_config = ConfigDict(from_attributes=True)

	id: int
	login: str
	email: str
	role: str
	is_active: bool
	created_at: datetime
	company: CompanyOut
	licenses: list[LicenseSummaryOut] = []
	orders: list[OrderSummaryOut] = []


class UserProfileUpdate(BaseModel):
	login: str | None = Field(default=None, min_length=3, max_length=255)
	email: EmailStr | None = None

	@field_validator("login")
	@classmethod
	def strip_login(cls, v: str | None) -> str | None:
		return v.strip() if v is not None else None

	@field_validator("email")
	@classmethod
	def normalize_email(cls, v: EmailStr | None) -> str | None:
		return str(v).strip().lower() if v is not None else None


class AdminUserUpdate(BaseModel):
	login: str | None = Field(default=None, min_length=3, max_length=255)
	email: EmailStr | None = None
	role: Literal["user", "admin"] | None = None
	is_active: bool | None = None
	company: CompanyUpdate | None = None

	@field_validator("login")
	@classmethod
	def strip_login(cls, v: str | None) -> str | None:
		return v.strip() if v is not None else None

	@field_validator("email")
	@classmethod
	def normalize_email(cls, v: EmailStr | None) -> str | None:
		return str(v).strip().lower() if v is not None else None


class UserCreate(BaseModel):

	login: str
	email: str
	password: str
	company_id: int
	role: Literal["user", "admin"] = "user"
