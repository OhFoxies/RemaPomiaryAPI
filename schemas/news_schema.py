from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NewsCreate(BaseModel):
	title: str = Field(min_length=2, max_length=255)
	content: str = Field(min_length=1)
	is_published: bool = False
	published_at: datetime | None = None


class NewsUpdate(BaseModel):
	title: str | None = Field(default=None, min_length=2, max_length=255)
	content: str | None = Field(default=None, min_length=1)
	is_published: bool | None = None
	published_at: datetime | None = None


class NewsOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	title: str
	content: str
	is_published: bool
	published_at: datetime | None = None
	created_at: datetime
	updated_at: datetime
