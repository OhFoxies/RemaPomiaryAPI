from collections import defaultdict

from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import generate_license_code, to_utc, utc_now
from models.license import License
from models.license_audit_log import LicenseAuditLog
from models.order import Order
from models.order_items import OrderItems
from models.user import User
from repositories.discount_repository import DiscountRepository
from repositories.order_repository import OrderRepository
from repositories.product_repository import ProductRepository
from repositories.user_repository import UserRepository
from schemas.order_schema import BankTransferDetailsOut, OrderCreate
from services.discount_service import calculate_discount_amount
from services.email_service import EmailService

CANCELLABLE_STATUSES = {"pending", "approved"}


class OrderService:
	def __init__(self, db: AsyncSession):
		self.db = db
		self.order_repo = OrderRepository(db)
		self.product_repo = ProductRepository(db)
		self.discount_repo = DiscountRepository(db)
		self.user_repo = UserRepository(db)
		self.email_service = EmailService(db)

	async def create_order(self, user: User, data: OrderCreate) -> Order:
		qty_by_product: dict[int, int] = defaultdict(int)
		for item in data.items:
			qty_by_product[item.product_id] += item.quantity

		product_ids = list(qty_by_product.keys())
		products = await self.product_repo.get_by_ids(product_ids)
		products_map = {p.id: p for p in products}

		for pid in product_ids:
			product = products_map.get(pid)
			if product is None or not product.is_active:
				raise HTTPException(
					status_code=status.HTTP_400_BAD_REQUEST,
					detail=f"Produkt o ID {pid} nie istnieje lub jest nieaktywny",
				)

		subtotal_amount = 0
		total_licenses = 0
		order_items: list[OrderItems] = []

		for pid, quantity in qty_by_product.items():
			product = products_map[pid]
			line_total = product.price * quantity
			subtotal_amount += line_total
			total_licenses += product.amount_of_licenses * quantity
			order_items.append(
				OrderItems(
					product_id=product.id,
					quantity=quantity,
					unit_price=product.price,
					product_name=product.name,
					licenses_per_unit=product.amount_of_licenses,
					line_total=line_total,
				)
			)

		discount_amount = 0
		discount_code_id: int | None = None
		discount_code_snapshot: str | None = None

		if data.discount_code:
			now = utc_now()
			reserved = await self.discount_repo.reserve_usage_atomic(
				data.discount_code, now=now
			)
			if reserved is None:
				existing = await self.discount_repo.get_by_code(data.discount_code)
				if existing is None:
					raise HTTPException(
						status_code=status.HTTP_404_NOT_FOUND,
						detail="Podany kod rabatowy nie istnieje",
					)
				if not existing.is_active:
					raise HTTPException(
						status_code=status.HTTP_400_BAD_REQUEST,
						detail="Kod rabatowy jest nieaktywny",
					)
				if to_utc(existing.expiry_date) <= now:
					raise HTTPException(
						status_code=status.HTTP_400_BAD_REQUEST,
						detail="Kod rabatowy wygasł",
					)
				raise HTTPException(
					status_code=status.HTTP_409_CONFLICT,
					detail="Limit użyć kodu rabatowego został wyczerpany",
				)

			discount_amount = calculate_discount_amount(
				reserved.type, reserved.value, subtotal_amount
			)
			discount_code_id = reserved.id
			discount_code_snapshot = reserved.code

		order_total = max(0, subtotal_amount - discount_amount)
		order_now = utc_now()

		order = Order(
			user_id=user.id,
			status="pending",
			date=order_now,
			subtotal_amount=subtotal_amount,
			discount_amount=discount_amount,
			order_total=order_total,
			total_licenses=total_licenses,
			discount_code_id=discount_code_id,
			discount_code_snapshot=discount_code_snapshot,
			terms_accepted_at=order_now,
			order_items=order_items,
		)
		self.db.add(order)
		await self.db.flush()
		order.transfer_reference = f"REMA-{order.id:06d}"

		await self.db.commit()
		created_order = await self.order_repo.get_by_id(order.id)
		assert created_order is not None

		await self.email_service.send_order_created_user(
			email=user.email,
			order_id=created_order.id,
			total_grosze=created_order.order_total,
			total_licenses=created_order.total_licenses,
			transfer_reference=created_order.transfer_reference,
		)
		await self.email_service.send_order_created_admin(
			order_id=created_order.id,
			user_email=user.email,
			total_grosze=created_order.order_total,
			total_licenses=created_order.total_licenses,
		)

		return created_order

	async def list_user_orders(
		self, user_id: int, skip: int = 0, limit: int = 100
	) -> list[Order]:
		return await self.order_repo.list_by_user(
			user_id=user_id, skip=skip, limit=limit
		)

	async def get_user_order(self, user_id: int, order_id: int) -> Order:
		order = await self.order_repo.get_by_id(order_id)
		if order is None or order.user_id != user_id:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono zamówienia",
			)
		return order

	async def get_transfer_details(
		self, user_id: int, order_id: int
	) -> BankTransferDetailsOut:
		order = await self.get_user_order(user_id, order_id)
		if order.status not in {"pending", "approved", "paid"}:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Dane do przelewu nie są dostępne dla anulowanego lub odrzuconego zamówienia",
			)
		return BankTransferDetailsOut(
			account_name=settings.BANK_ACCOUNT_NAME,
			account_number=settings.BANK_ACCOUNT_NUMBER,
			bank_name=settings.BANK_NAME,
			currency=settings.BANK_TRANSFER_CURRENCY,
			amount=order.order_total,
			transfer_reference=order.transfer_reference or f"REMA-{order.id:06d}",
			instructions=settings.BANK_TRANSFER_INSTRUCTIONS,
		)

	async def cancel_user_order(self, user: User, order_id: int) -> Order:
		order = await self.get_user_order(user.id, order_id)
		if order.status not in CANCELLABLE_STATUSES:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail=f"Nie można anulować zamówienia o statusie '{order.status}'",
			)

		now = utc_now()
		stmt = (
			update(Order)
			.where(Order.id == order.id)
			.where(Order.user_id == user.id)
			.where(Order.status.in_(list(CANCELLABLE_STATUSES)))
			.values(status="cancelled", cancelled_at=now)
			.returning(Order.id)
		)
		updated_id = (await self.db.execute(stmt)).scalar_one_or_none()
		if updated_id is None:
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail="Status zamówienia zmienił się i nie można go anulować",
			)

		if order.discount_code_id is not None:
			await self.discount_repo.release_usage_atomic(order.discount_code_id)

		await self.db.commit()
		updated = await self.order_repo.get_by_id(order.id)
		assert updated is not None

		await self.email_service.send_order_cancelled(
			email=user.email, order_id=updated.id
		)
		return updated


	async def list_all_orders(
		self,
		status_filter: str | None = None,
		user_id: int | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[Order]:
		return await self.order_repo.list_all(
			status=status_filter, user_id=user_id, skip=skip, limit=limit
		)

	async def get_admin_order(self, order_id: int) -> Order:
		order = await self.order_repo.get_by_id(order_id, with_user=True)
		if order is None:
			raise HTTPException(
				status_code=status.HTTP_404_NOT_FOUND,
				detail="Nie znaleziono zamówienia",
			)
		return order

	async def approve_order(
		self, order_id: int, admin_note: str | None = None
	) -> Order:
		now = utc_now()
		stmt = (
			update(Order)
			.where(Order.id == order_id)
			.where(Order.status == "pending")
			.values(
				status="approved",
				approved_at=now,
				admin_note=admin_note,
			)
			.returning(Order.id)
		)
		updated_id = (await self.db.execute(stmt)).scalar_one_or_none()
		if updated_id is None:
			existing = await self.order_repo.get_by_id(order_id)
			if existing is None:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Nie znaleziono zamówienia",
				)
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail=f"Można zatwierdzić wyłącznie zamówienie 'pending' (obecny status: '{existing.status}')",
			)

		await self.db.commit()
		order = await self.get_admin_order(order_id)

		if order.user is not None:
			await self.email_service.send_order_approved_with_transfer(
				email=order.user.email,
				order_id=order.id,
				total_grosze=order.order_total,
				transfer_reference=order.transfer_reference or f"REMA-{order.id:06d}",
			)
		return order

	async def reject_order(self, order_id: int, reason: str) -> Order:
		now = utc_now()
		stmt = (
			update(Order)
			.where(Order.id == order_id)
			.where(Order.status.in_(["pending", "approved"]))
			.values(
				status="rejected",
				rejected_at=now,
				admin_note=reason,
			)
			.returning(Order.id)
		)
		updated_id = (await self.db.execute(stmt)).scalar_one_or_none()
		if updated_id is None:
			existing = await self.order_repo.get_by_id(order_id)
			if existing is None:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Nie znaleziono zamówienia",
				)
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail=f"Nie można odrzucić zamówienia o statusie '{existing.status}'",
			)

		order_row = await self.order_repo.get_by_id(order_id)
		if order_row is not None and order_row.discount_code_id is not None:
			await self.discount_repo.release_usage_atomic(order_row.discount_code_id)

		await self.db.commit()
		order = await self.get_admin_order(order_id)

		if order.user is not None:
			await self.email_service.send_order_rejected(
				email=order.user.email,
				order_id=order.id,
				reason=reason,
			)
		return order

	async def confirm_payment(
		self,
		admin: User,
		order_id: int,
		admin_note: str | None = None,
	) -> Order:
		now = utc_now()
		update_values = {
			"status": "paid",
			"paid_at": now,
			"licenses_granted_at": now,
		}
		if admin_note is not None:
			update_values["admin_note"] = admin_note

		stmt = (
			update(Order)
			.where(Order.id == order_id)
			.where(Order.status.in_(["pending", "approved"]))
			.where(Order.licenses_granted_at.is_(None))
			.values(**update_values)
			.returning(Order.id)
		)
		updated_id = (await self.db.execute(stmt)).scalar_one_or_none()

		if updated_id is None:
			await self.db.rollback()
			existing = await self.order_repo.get_by_id(order_id)
			if existing is None:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Nie znaleziono zamówienia",
				)
			if existing.status == "paid" or existing.licenses_granted_at is not None:
				raise HTTPException(
					status_code=status.HTTP_409_CONFLICT,
					detail="Płatność została już wcześniej potwierdzona i licencje zostały przyznane",
				)
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail=f"Nie można potwierdzić płatności dla zamówienia o statusie '{existing.status}'",
			)

		order = await self.order_repo.get_by_id(order_id, with_user=True)
		assert order is not None

		generated_licenses: list[License] = []

		for item in order.order_items:
			count = item.quantity * item.licenses_per_unit
			for _ in range(count):
				lic = License(
					user_id=order.user_id,
					order_id=order.id,
					product_id=item.product_id,
					expiry_date=None,
					is_activated=False,
					is_revoked=False,
					device=None,
					license_code=generate_license_code(),
				)
				self.db.add(lic)
				generated_licenses.append(lic)

		await self.db.flush()

		for lic in generated_licenses:
			self.db.add(
				LicenseAuditLog(
					license_id=lic.id,
					actor_user_id=admin.id,
					action="granted_from_order",
					previous_user_id=None,
					new_user_id=order.user_id,
					details=f"Automatyczne przyznanie po potwierdzeniu płatności za zamówienie #{order.id}",
				)
			)

		await self.db.commit()
		refreshed = await self.get_admin_order(order.id)

		if refreshed.user is not None:
			await self.email_service.send_payment_confirmed_and_licenses(
				email=refreshed.user.email,
				order_id=refreshed.id,
				license_codes=[lic.license_code for lic in generated_licenses],
			)

		return refreshed

	async def admin_cancel_order(
		self, order_id: int, reason: str | None = None
	) -> Order:
		now = utc_now()
		stmt = (
			update(Order)
			.where(Order.id == order_id)
			.where(Order.status.in_(["pending", "approved"]))
			.values(
				status="cancelled",
				cancelled_at=now,
				admin_note=reason,
			)
			.returning(Order.id)
		)
		updated_id = (await self.db.execute(stmt)).scalar_one_or_none()
		if updated_id is None:
			existing = await self.order_repo.get_by_id(order_id)
			if existing is None:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Nie znaleziono zamówienia",
				)
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail=f"Nie można anulować zamówienia o statusie '{existing.status}'",
			)

		order_row = await self.order_repo.get_by_id(order_id)
		if order_row is not None and order_row.discount_code_id is not None:
			await self.discount_repo.release_usage_atomic(order_row.discount_code_id)

		await self.db.commit()
		order = await self.get_admin_order(order_id)

		if order.user is not None:
			await self.email_service.send_order_cancelled(
				email=order.user.email, order_id=order.id
			)
		return order
