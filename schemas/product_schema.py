from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LicenseProductCreate(BaseModel):
	name: str = Field(min_length=2, max_length=255, examples=["Pakiet 5 licencji"])
	price: int = Field(gt=0, description="Cena w groszach (np. 49900 = 499,00 PLN)", examples=[49900])
	description: str = Field(min_length=1, examples=["Pakiet 5 rocznych licencji RemaPomiary"])
	amount_of_licenses: int = Field(ge=1, description="Liczba licencji w pakiecie", examples=[5])
	is_active: bool = True


class LicenseProductUpdate(BaseModel):
	name: str | None = Field(default=None, min_length=2, max_length=255)
	price: int | None = Field(default=None, gt=0, description="Cena w groszach")
	description: str | None = Field(default=None, min_length=1)
	amount_of_licenses: int | None = Field(default=None, ge=1)
	is_active: bool | None = None


class LicenseProductOut(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	id: int
	name: str
	price: int
	description: str
	amount_of_licenses: int
	is_active: bool
	created_at: datetime
	updated_at: datetime
