from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TicketStatus = Literal["open", "in_progress", "waiting_for_user", "closed"]
TicketPriority = Literal["low", "normal", "high", "urgent"]


class TicketCreate(BaseModel):
	subject: str = Field(min_length=3, max_length=255)
	initial_content: str = Field(min_length=1)
	priority: TicketPriority = "normal"


class TicketMessageCreate(BaseModel):
	content: str = Field(min_length=1)


class TicketStatusUpdate(BaseModel):
	status: TicketStatus


class TicketPriorityUpdate(BaseModel):
	priority: TicketPriority


class TicketMessageOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	ticket_id: int
	author_id: int
	author_role: str
	content: str
	created_at: datetime


class TicketOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	ticket_number: str
	user_id: int
	subject: str
	initial_content: str
	status: str
	priority: str
	created_at: datetime
	updated_at: datetime
	closed_at: datetime | None = None


class TicketDetailOut(TicketOut):
	messages: list[TicketMessageOut] = []
