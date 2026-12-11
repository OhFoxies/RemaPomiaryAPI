from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmailSendRequest(BaseModel):
	email: EmailStr
	subject: str = Field(min_length=1, max_length=255)
	message: str = Field(min_length=1)


class EmailLogOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	recipient: str
	email_type: str
	subject: str
	status: str
	error_message: str | None = None
	attempts: int
	created_at: datetime
	sent_at: datetime | None = None
