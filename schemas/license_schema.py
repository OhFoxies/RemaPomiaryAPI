from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LicenseCreateAdmin(BaseModel):
	user_id: int = Field(gt=0)
	expiry_date: datetime | None = Field(
		default=None,
		description="Brak daty oznacza licencję dożywotnią (bezterminową)",
	)
	product_id: int | None = Field(default=None, gt=0)
	is_activated: bool = False
	device: str | None = Field(default=None, max_length=255)
	note: str | None = Field(default=None, max_length=500)


class LicenseUpdateAdmin(BaseModel):
	expiry_date: datetime | None = None
	is_activated: bool | None = None
	is_revoked: bool | None = None
	device: str | None = Field(default=None, max_length=255)
	note: str | None = Field(default=None, max_length=500)


class LicenseRevokeRequest(BaseModel):
	reason: str | None = Field(default=None, max_length=500)


class LicenseTransferRequest(BaseModel):
	new_user_id: int = Field(gt=0)
	note: str | None = Field(default=None, max_length=500)


class LicenseAuditLogOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	license_id: int
	actor_user_id: int | None = None
	action: str
	previous_user_id: int | None = None
	new_user_id: int | None = None
	details: str | None = None
	created_at: datetime


class LicenseOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	user_id: int
	license_code: str
	expiry_date: datetime | None = None
	is_activated: bool
	is_revoked: bool
	device: str | None = None
	order_id: int | None = None
	product_id: int | None = None
	created_at: datetime
	activated_at: datetime | None = None
	last_refreshed_at: datetime | None = None
	refresh_due_at: datetime | None = None
	computed_status: str = "free"


class LicenseDetailOut(LicenseOut):
	audit_logs: list[LicenseAuditLogOut] = []
