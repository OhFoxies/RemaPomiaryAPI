from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):

	identifier: str = Field(
		min_length=3,
		max_length=255,
		description="Login lub adres e-mail użytkownika",
		examples=["jan@firma.pl"],
	)
	password: str = Field(
		min_length=1,
		max_length=255,
		description="Hasło użytkownika",
	)

	@field_validator("identifier")
	@classmethod
	def strip_identifier(cls, v: str) -> str:
		return v.strip()


class TokenPairResponse(BaseModel):
	access_token: str
	refresh_token: str
	token_type: str = "bearer"
	expires_in_minutes: int


class RefreshTokenRequest(BaseModel):
	refresh_token: str = Field(min_length=10, description="Aktywny refresh token JWT")


class LogoutRequest(BaseModel):
	refresh_token: str = Field(min_length=10, description="Refresh token do unieważnienia")


class ChangePasswordRequest(BaseModel):
	current_password: str = Field(min_length=1, max_length=255)
	new_password: str = Field(min_length=8, max_length=255)


class PasswordResetRequest(BaseModel):
	email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
	token: str = Field(min_length=10, description="Jednorazowy token z wiadomości e-mail")
	new_password: str = Field(min_length=8, max_length=255)
