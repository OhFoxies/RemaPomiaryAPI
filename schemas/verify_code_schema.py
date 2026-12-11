from pydantic import BaseModel, Field


class VerifyCodeRequest(BaseModel):

	token: str = Field(description="Tymczasowy token rejestracyjny z /createAccount")
	code: str = Field(
		min_length=6,
		max_length=6,
		pattern=r"\d{6}",
		description="6-cyfrowy kod weryfikacyjny z e-maila",
	)


class VerificationSecrets(BaseModel):

	code: str
	link_token: str
