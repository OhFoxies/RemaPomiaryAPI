from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import to_utc, utc_now
from models.discount_code import DiscountCode
from repositories.discount_repository import DiscountRepository
from schemas.discount_schema import (
	DiscountCodeCreate,
	DiscountCodeUpdate,
	DiscountValidateResponse,
)


def calculate_discount_amount(
	discount_type: str, value: int, subtotal_amount: int
) -> int:
	if subtotal_amount <= 0:
		return 0
	if discount_type == "fixed":
		return min(value, subtotal_amount)
	if discount_type == "percent":
		return min((subtotal_amount * value) // 100, subtotal_amount)
	raise ValueError(f"Nieznany typ rabatu: {discount_type}")


class DiscountService:
	def __init__(self, db: AsyncSession):
		self.repo = DiscountRepository(db)

	async def create_discount(self, data: DiscountCodeCreate) -> DiscountCode:
		existing = await self.repo.get_by_code(data.code)
		if existing is not None:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Kod rabatowy o tej nazwie już istnieje",
			)
		payload = data.model_dump()
		payload["expiry_date"] = to_utc(data.expiry_date)
		return await self.repo.create(payload)

	async def list_discounts(
		self,
		is_active: bool | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[DiscountCode]:
		return await self.repo.list_all(
			is_active=is_active, skip=skip, limit=limit
		)

	async def get_discount(self, discount_id: int) -> DiscountCode:
		dc = await self.repo.get_by_id(discount_id)
		if dc is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono kodu rabatowego",
			)
		return dc

	async def update_discount(
		self, discount_id: int, data: DiscountCodeUpdate
	) -> DiscountCode:
		dc = await self.get_discount(discount_id)
		updates = data.model_dump(exclude_none=True)

		next_type = updates.get("type", dc.type)
		next_value = updates.get("value", dc.value)
		if next_type == "percent" and next_value > 100:
			raise HTTPException(
				status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
				detail="Rabat procentowy nie może przekraczać 100%",
			)

		if "expiry_date" in updates:
			updates["expiry_date"] = to_utc(updates["expiry_date"])

		for field, val in updates.items():
			setattr(dc, field, val)
		return await self.repo.save(dc)

	async def deactivate_discount(self, discount_id: int) -> DiscountCode:
		dc = await self.get_discount(discount_id)
		dc.is_active = False
		return await self.repo.save(dc)

	async def validate_for_preview(
		self, code: str, subtotal_amount: int
	) -> DiscountValidateResponse:
		dc = await self.repo.get_by_code(code)
		if dc is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Kod rabatowy nie istnieje",
			)
		if not dc.is_active:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Kod rabatowy jest nieaktywny",
			)
		if to_utc(dc.expiry_date) <= utc_now():
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="Kod rabatowy wygasł",
			)
		if dc.used_count >= dc.max_usages:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Limit użyć kodu rabatowego został wyczerpany",
			)

		discount_amount = calculate_discount_amount(
			dc.type, dc.value, subtotal_amount
		)
		return DiscountValidateResponse(
			valid=True,
			code=dc.code,
			type=dc.type,
			value=dc.value,
			discount_amount=discount_amount,
			final_total=max(0, subtotal_amount - discount_amount),
		)
