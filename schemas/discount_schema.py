from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DiscountCodeCreate(BaseModel):
	code: str = Field(min_length=2, max_length=64, examples=["PROMO20"])
	max_usages: int = Field(ge=1, examples=[100])
	type: Literal["fixed", "percent"] = Field(examples=["percent"])
	value: int = Field(gt=0, description="Kwota w groszach (fixed) lub procent 1-100 (percent)", examples=[20])
	expiry_date: datetime
	is_active: bool = True

	@field_validator("code")
	@classmethod
	def normalize_code(cls, v: str) -> str:
		return v.strip().upper()

	@model_validator(mode="after")
	def validate_percent_range(self):
		if self.type == "percent" and self.value > 100:
			raise ValueError("Rabat procentowy nie może przekraczać 100%")
		return self


class DiscountCodeUpdate(BaseModel):
	max_usages: int | None = Field(default=None, ge=1)
	type: Literal["fixed", "percent"] | None = None
	value: int | None = Field(default=None, gt=0)
	expiry_date: datetime | None = None
	is_active: bool | None = None


class DiscountCodeOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	code: str
	max_usages: int
	used_count: int
	type: str
	value: int
	creation_date: datetime
	expiry_date: datetime
	is_active: bool


class DiscountValidateRequest(BaseModel):
	code: str = Field(min_length=1, max_length=64)
	subtotal_amount: int = Field(ge=0, description="Wartość zamówienia przed rabatem w groszach")

	@field_validator("code")
	@classmethod
	def normalize_code(cls, v: str) -> str:
		return v.strip().upper()


class DiscountValidateResponse(BaseModel):
	valid: bool
	code: str
	type: str
	value: int
	discount_amount: int
	final_total: int
