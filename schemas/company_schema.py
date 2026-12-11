from datetime import datetime

from pydantic import BaseModel, ConfigDict

from schemas.user_schema import LicenseSummaryOut, OrderSummaryOut


class CompanyUserSummaryOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	login: str
	email: str
	role: str
	is_active: bool
	created_at: datetime


class AdminCompanyOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	company_name: str
	nip: str
	street: str
	city: str
	postal_code: str
	users: list[CompanyUserSummaryOut] = []


class AdminCompanyDetailOut(AdminCompanyOut):
	licenses: list[LicenseSummaryOut] = []
	orders: list[OrderSummaryOut] = []
