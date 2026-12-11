from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

OrderStatus = Literal[
	"pending",
	"approved",
	"paid",
	"rejected",
	"cancelled",
]


class OrderItemCreate(BaseModel):
	product_id: int = Field(gt=0)
	quantity: int = Field(ge=1, le=1000)


class OrderCreate(BaseModel):
	items: list[OrderItemCreate] = Field(min_length=1)
	discount_code: str | None = Field(default=None, max_length=64)
	terms_accepted: bool = Field(
		description="Wymagana akceptacja regulaminu sprzedaży",
		examples=[True],
	)
	license_agreement_accepted: bool = Field(
		description="Wymagana akceptacja umowy licencyjnej",
		examples=[True],
	)

	@field_validator("discount_code")
	@classmethod
	def normalize_discount(cls, v: str | None) -> str | None:
		if v is None:
			return None
		cleaned = v.strip().upper()
		return cleaned or None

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


class OrderItemOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	order_id: int
	product_id: int
	product_name: str
	quantity: int
	unit_price: int
	licenses_per_unit: int
	line_total: int


class BankTransferDetailsOut(BaseModel):
	account_name: str
	account_number: str
	bank_name: str
	currency: str
	amount: int
	transfer_reference: str
	instructions: str


class OrderOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	user_id: int
	status: str
	date: datetime
	subtotal_amount: int
	discount_amount: int
	order_total: int
	total_licenses: int
	discount_code_snapshot: str | None = None
	transfer_reference: str | None = None
	admin_note: str | None = None
	approved_at: datetime | None = None
	paid_at: datetime | None = None
	licenses_granted_at: datetime | None = None
	rejected_at: datetime | None = None
	cancelled_at: datetime | None = None
	terms_accepted_at: datetime | None = None
	transfer_details: BankTransferDetailsOut | None = None
	order_items: list[OrderItemOut] = []


class OrderApproveRequest(BaseModel):
	admin_note: str | None = Field(default=None, max_length=1000)


class OrderRejectRequest(BaseModel):
	reason: str = Field(min_length=2, max_length=1000)


class OrderAdminCancelRequest(BaseModel):
	reason: str | None = Field(default=None, max_length=1000)


class OrderConfirmPaymentRequest(BaseModel):
	admin_note: str | None = Field(default=None, max_length=1000)
