import re

from pydantic import BaseModel, EmailStr, Field, field_validator


def normalize_nip(value: str) -> str:
	cleaned = re.sub(r"[\s-]+", "", value.strip())
	if not re.fullmatch(r"\d{10}", cleaned):
		raise ValueError("NIP musi składać się z dokładnie 10 cyfr")
	return cleaned


def normalize_postal_code(value: str) -> str:
	cleaned = value.strip()
	if not re.fullmatch(r"\d{2}-\d{3}", cleaned):
		raise ValueError("Kod pocztowy musi mieć format XX-XXX (np. 00-001)")
	return cleaned


class RegistrationCreate(BaseModel):

	login: str = Field(
		min_length=3,
		max_length=255,
		description="Unikalny login użytkownika",
		examples=["jan_kowalski"],
	)
	email: EmailStr = Field(
		description="Unikalny adres e-mail",
		examples=["jan@firma.pl"],
	)
	password: str = Field(
		min_length=8,
		max_length=255,
		description="Hasło użytkownika (minimum 8 znaków)",
		examples=["SilneHaslo123!"],
	)

	company_name: str = Field(
		min_length=2,
		max_length=255,
		description="Nazwa firmy",
		examples=["Rema Elektro Sp. z o.o."],
	)
	nip: str = Field(
		min_length=10,
		max_length=20,
		description="10-cyfrowy NIP firmy",
		examples=["5260250995"],
	)
	street: str = Field(
		min_length=2,
		max_length=255,
		description="Ulica i numer",
		examples=["ul. Elektryczna 10"],
	)
	city: str = Field(
		min_length=2,
		max_length=255,
		description="Miasto",
		examples=["Warszawa"],
	)
	postal_code: str = Field(
		min_length=6,
		max_length=10,
		description="Kod pocztowy w formacie XX-XXX",
		examples=["00-001"],
	)
	terms_accepted: bool = Field(
		description="Wymagana akceptacja regulaminu portalu",
		examples=[True],
	)
	license_agreement_accepted: bool = Field(
		description="Wymagana akceptacja umowy licencyjnej",
		examples=[True],
	)

	@field_validator("login", "company_name", "street", "city")
	@classmethod
	def strip_text(cls, v: str) -> str:
		stripped = v.strip()
		if not stripped:
			raise ValueError("Pole nie może być puste")
		return stripped

	@field_validator("email")
	@classmethod
	def normalize_email(cls, v: EmailStr) -> str:
		return str(v).strip().lower()

	@field_validator("nip")
	@classmethod
	def validate_nip(cls, v: str) -> str:
		return normalize_nip(v)

	@field_validator("postal_code")
	@classmethod
	def validate_postal_code(cls, v: str) -> str:
		return normalize_postal_code(v)

	@field_validator("terms_accepted")
	@classmethod
	def validate_terms(cls, v: bool) -> bool:
		if not v:
			raise ValueError("Wymagana jest akceptacja regulaminu")
		return v

	@field_validator("license_agreement_accepted")
	@classmethod
	def validate_license_agreement(cls, v: bool) -> bool:
		if not v:
			raise ValueError("Wymagana jest akceptacja umowy licencyjnej")
		return v


class RegistrationResponse(BaseModel):

	message: str
	registration_token: str
	token_type: str = "bearer"
	expires_in_minutes: int


class VerificationResponse(BaseModel):

	message: str
	access_token: str
	refresh_token: str
	token_type: str = "bearer"
	user_id: int
	login: str
	role: str
