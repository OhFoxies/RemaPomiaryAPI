import html
import logging

from fastapi_mail import FastMail, MessageSchema, MessageType
from pydantic import NameEmail
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import utc_now
from mails.mail_service import build_mail_config
from mails.mail_template import footer, header
from models.email_log import EmailLog
from repositories.email_log_repository import EmailLogRepository

logger = logging.getLogger(__name__)


def _wrap_html(title: str, body_inner: str) -> str:
	return f"""{header()}
			<tr>
			<td class="mobile-pad" style="padding: 36px 40px;">
				<h1 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 700; color: #111827;">
				{html.escape(title)}
				</h1>
				{body_inner}
			</td>
			</tr>
		{footer()}"""


class EmailService:

	def __init__(self, db: AsyncSession):
		self.db = db
		self.repo = EmailLogRepository(db)

	async def _send_raw(
		self,
		recipient: str,
		subject: str,
		body_html: str,
		recipient_name: str | None = None,
	) -> None:
		target = (
			NameEmail(name=recipient_name, email=recipient)
			if recipient_name
			else recipient
		)
		message = MessageSchema(
			subject=subject,
			recipients=[target],
			body=body_html,
			subtype=MessageType.html,
		)
		fm = FastMail(config=build_mail_config())
		await fm.send_message(message)

	async def send_and_log(
		self,
		recipient: str,
		email_type: str,
		subject: str,
		body_html: str,
		recipient_name: str | None = None,
	) -> EmailLog:
		log = await self.repo.create(
			recipient=recipient,
			email_type=email_type,
			subject=subject,
			body_html=body_html,
		)
		return await self.deliver_log(log, recipient_name=recipient_name)

	async def deliver_log(
		self,
		log: EmailLog,
		recipient_name: str | None = None,
	) -> EmailLog:
		log.attempts += 1
		try:
			await self._send_raw(
				recipient=log.recipient,
				subject=log.subject,
				body_html=log.body_html,
				recipient_name=recipient_name,
			)
			log.status = "sent"
			log.sent_at = utc_now()
			log.error_message = None
		except Exception as exc:
			log.status = "failed"
			log.error_message = str(exc)[:2000]
			logger.exception(
				"Błąd wysyłki e-maila (id=%s, type=%s, recipient=%s): %s",
				log.id,
				log.email_type,
				log.recipient,
				exc,
			)
		return await self.repo.save(log)

	async def retry_failed_log(self, log_id: int) -> EmailLog | None:
		log = await self.repo.get_by_id(log_id)
		if log is None:
			return None
		return await self.deliver_log(log)


	async def send_registration_verification(
		self,
		email: str,
		company_name: str,
		code: str,
		link_token: str,
	) -> EmailLog:
		safe_company = html.escape(company_name)
		verify_url = f"{settings.FRONTEND_BASE_URL}/registration/verify/{link_token}"
		body = f"""
			<p style="margin: 0 0 20px 0; font-size: 15px; line-height: 1.6; color: #4b5563;">
			Cześć {safe_company},<br>
			aby dokończyć rejestrację w RemaPomiary, kliknij poniższy przycisk albo wpisz kod weryfikacyjny.
			</p>
			<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin: 24px 0;">
			<tr><td align="center">
				<a href="{verify_url}" style="display:inline-block;background-color:#2563eb;color:#ffffff;padding:14px 26px;border-radius:8px;text-decoration:none;font-size:15px;font-weight:600;">
				Potwierdź konto
				</a>
			</td></tr>
			</table>
			<p style="margin: 0 0 16px 0; font-size: 13px; color: #6b7280;">
			Link: <a href="{verify_url}" style="color:#2563eb;word-break:break-all;">{verify_url}</a>
			</p>
			<div style="background-color:#f9fafb;border:2px dashed #d1d5db;border-radius:8px;padding:18px;text-align:center;margin:16px 0;">
			<span style="font-family:monospace;font-size:32px;font-weight:700;letter-spacing:8px;color:#111827;">{html.escape(code)}</span>
			</div>
			<p style="margin:0;font-size:13px;color:#6b7280;">Kod i link są ważne przez <strong>{settings.LINK_TOKEN_EXPIRE_MINUTES} minut</strong>.</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="registration",
			subject="Potwierdź rejestrację - RemaPomiary",
			body_html=_wrap_html("Potwierdź swój adres e-mail", body),
			recipient_name=company_name,
		)

	async def send_account_activated(self, email: str, login: str) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Cześć <strong>{html.escape(login)}</strong>,<br>
			Twoje konto w systemie RemaPomiary zostało pomyślnie aktywowane. Możesz już zalogować się i zamawiać licencje.
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="account_activation",
			subject="Konto aktywowane - RemaPomiary",
			body_html=_wrap_html("Witamy w RemaPomiary!", body),
		)

	async def send_password_reset(self, email: str, login: str, raw_token: str) -> EmailLog:
		reset_url = f"{settings.FRONTEND_BASE_URL}/reset-password?token={raw_token}"
		body = f"""
			<p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#4b5563;">
			Cześć <strong>{html.escape(login)}</strong>,<br>
			otrzymaliśmy prośbę o zresetowanie hasła do Twojego konta.
			</p>
			<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:20px 0;">
			<tr><td align="center">
				<a href="{reset_url}" style="display:inline-block;background-color:#2563eb;color:#ffffff;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:600;">
				Ustaw nowe hasło
				</a>
			</td></tr>
			</table>
			<p style="margin:0 0 8px 0;font-size:13px;color:#6b7280;">Token jednorazowy (ważny {settings.PASSWORD_RESET_EXPIRE_MINUTES} min): <code>{html.escape(raw_token)}</code></p>
			<p style="margin:0;font-size:13px;color:#6b7280;">Jeśli to nie Ty prosiłeś o zmianę hasła, zignoruj tę wiadomość.</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="password_reset",
			subject="Reset hasła - RemaPomiary",
			body_html=_wrap_html("Reset hasła", body),
		)

	async def send_order_created_user(
		self,
		email: str,
		order_id: int,
		total_grosze: int,
		total_licenses: int,
		transfer_reference: str | None = None,
	) -> EmailLog:
		amount_pln = f"{total_grosze / 100:.2f} {settings.BANK_TRANSFER_CURRENCY}"
		ref = transfer_reference or f"REMA-{order_id:06d}"
		body = f"""
			<p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#4b5563;">
			Twoje zamówienie nr <strong>#{order_id}</strong> zostało złożone i <strong>oczekuje na płatność</strong>.<br>
			Liczba dożywotnich licencji: <strong>{total_licenses}</strong><br>
			Kwota do zapłaty: <strong>{amount_pln}</strong>
			</p>
			<div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:16px;font-size:14px;line-height:1.7;color:#111827;">
			<strong>Dane do przelewu tradycyjnego:</strong><br>
			<strong>Odbiorca:</strong> {html.escape(settings.BANK_ACCOUNT_NAME)}<br>
			<strong>Bank:</strong> {html.escape(settings.BANK_NAME)}<br>
			<strong>Numer konta:</strong> {html.escape(settings.BANK_ACCOUNT_NUMBER)}<br>
			<strong>Kwota:</strong> {amount_pln}<br>
			<strong>Tytuł przelewu:</strong> {html.escape(ref)}
			</div>
			<p style="margin:14px 0 0 0;font-size:13px;color:#6b7280;">{html.escape(settings.BANK_TRANSFER_INSTRUCTIONS)}</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="order_created",
			subject=f"Zamówienie #{order_id} złożone - dane do przelewu - RemaPomiary",
			body_html=_wrap_html(f"Zamówienie #{order_id} - oczekuje na płatność", body),
		)

	async def send_order_created_admin(
		self, order_id: int, user_email: str, total_grosze: int, total_licenses: int
	) -> EmailLog:
		amount_pln = f"{total_grosze / 100:.2f} PLN"
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Złożono nowe zamówienie nr <strong>#{order_id}</strong> przez użytkownika <strong>{html.escape(user_email)}</strong>.<br>
			Liczba licencji: <strong>{total_licenses}</strong><br>
			Kwota: <strong>{amount_pln}</strong><br>
			Zaloguj się do panelu administratora, aby zatwierdzić zamówienie.
			</p>
		"""
		return await self.send_and_log(
			recipient=settings.effective_admin_email,
			email_type="order_created_admin",
			subject=f"[ADMIN] Nowe zamówienie #{order_id}",
			body_html=_wrap_html(f"Nowe zamówienie #{order_id}", body),
		)

	async def send_order_approved_with_transfer(
		self,
		email: str,
		order_id: int,
		total_grosze: int,
		transfer_reference: str,
	) -> EmailLog:
		amount_pln = f"{total_grosze / 100:.2f} {settings.BANK_TRANSFER_CURRENCY}"
		body = f"""
			<p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#4b5563;">
			Twoje zamówienie nr <strong>#{order_id}</strong> zostało zatwierdzone. Prosimy o wykonanie przelewu tradycyjnego na poniższe dane:
			</p>
			<div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:16px;font-size:14px;line-height:1.7;color:#111827;">
			<strong>Odbiorca:</strong> {html.escape(settings.BANK_ACCOUNT_NAME)}<br>
			<strong>Bank:</strong> {html.escape(settings.BANK_NAME)}<br>
			<strong>Numer konta:</strong> {html.escape(settings.BANK_ACCOUNT_NUMBER)}<br>
			<strong>Kwota:</strong> {amount_pln}<br>
			<strong>Tytuł przelewu:</strong> {html.escape(transfer_reference)}
			</div>
			<p style="margin:16px 0 0 0;font-size:13px;color:#6b7280;">{html.escape(settings.BANK_TRANSFER_INSTRUCTIONS)}</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="order_approved_transfer_details",
			subject=f"Zamówienie #{order_id} zatwierdzone - dane do przelewu",
			body_html=_wrap_html(f"Dane do przelewu - zamówienie #{order_id}", body),
		)

	async def send_order_rejected(
		self, email: str, order_id: int, reason: str
	) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Twoje zamówienie nr <strong>#{order_id}</strong> zostało odrzucone.<br>
			<strong>Powód:</strong> {html.escape(reason)}
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="order_rejected",
			subject=f"Zamówienie #{order_id} odrzucone - RemaPomiary",
			body_html=_wrap_html(f"Zamówienie #{order_id} odrzucone", body),
		)

	async def send_order_cancelled(self, email: str, order_id: int) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Zamówienie nr <strong>#{order_id}</strong> zostało anulowane zgodnie z Twoją dyspozycją.
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="order_cancelled",
			subject=f"Zamówienie #{order_id} anulowane - RemaPomiary",
			body_html=_wrap_html(f"Zamówienie #{order_id} anulowane", body),
		)

	async def send_payment_confirmed_and_licenses(
		self, email: str, order_id: int, license_codes: list[str]
	) -> EmailLog:
		codes_html = "".join(
			f"<li style='font-family:monospace;font-size:14px;'>{html.escape(c)}</li>"
			for c in license_codes
		)
		body = f"""
			<p style="margin:0 0 12px 0;font-size:15px;line-height:1.6;color:#4b5563;">
			Płatność za zamówienie nr <strong>#{order_id}</strong> została zaksięgowana.
			Przyznano następujące licencje ({len(license_codes)}):
			</p>
			<ul style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:16px 28px;margin:0;">
			{codes_html}
			</ul>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="payment_confirmed_licenses_granted",
			subject=f"Płatność potwierdzona i licencje przyznane - zamówienie #{order_id}",
			body_html=_wrap_html("Płatność potwierdzona!", body),
		)

	async def send_license_granted(
		self, email: str, license_code: str, expiry_date_str: str
	) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Przyznano Ci nową licencję RemaPomiary:<br>
			<strong>Kod licencji:</strong> <code>{html.escape(license_code)}</code><br>
			<strong>Ważna do:</strong> {html.escape(expiry_date_str)}
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="license_granted",
			subject="Przyznano nową licencję - RemaPomiary",
			body_html=_wrap_html("Nowa licencja RemaPomiary", body),
		)

	async def send_license_revoked(
		self, email: str, license_code: str, reason: str | None = None
	) -> EmailLog:
		reason_line = (
			f"<br><strong>Powód:</strong> {html.escape(reason)}" if reason else ""
		)
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Licencja <code>{html.escape(license_code)}</code> została odebrana przez administratora.{reason_line}
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="license_revoked",
			subject="Licencja została odebrana - RemaPomiary",
			body_html=_wrap_html("Odebranie licencji", body),
		)

	async def send_ticket_created(
		self, email: str, ticket_number: str, subject_text: str
	) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Utworzono nowe zgłoszenie <strong>{html.escape(ticket_number)}</strong>:<br>
			<strong>Temat:</strong> {html.escape(subject_text)}
			</p>
		"""
		return await self.send_and_log(
			recipient=email,
			email_type="ticket_created",
			subject=f"Zgłoszenie {ticket_number}: {subject_text}",
			body_html=_wrap_html(f"Zgłoszenie {ticket_number}", body),
		)

	async def send_ticket_new_message(
		self,
		recipient_email: str,
		ticket_number: str,
		author_label: str,
		message_preview: str,
	) -> EmailLog:
		body = f"""
			<p style="margin:0 0 12px 0;font-size:15px;line-height:1.6;color:#4b5563;">
			Nowa odpowiedź w zgłoszeniu <strong>{html.escape(ticket_number)}</strong> od <strong>{html.escape(author_label)}</strong>:
			</p>
			<blockquote style="margin:0;padding:12px 16px;background:#f9fafb;border-left:4px solid #2563eb;color:#374151;">
			{html.escape(message_preview[:500])}
			</blockquote>
		"""
		return await self.send_and_log(
			recipient=recipient_email,
			email_type="ticket_message",
			subject=f"Nowa wiadomość w zgłoszeniu {ticket_number}",
			body_html=_wrap_html(f"Zgłoszenie {ticket_number} - nowa wiadomość", body),
		)

	async def send_ticket_status_changed(
		self, recipient_email: str, ticket_number: str, new_status: str
	) -> EmailLog:
		body = f"""
			<p style="margin:0;font-size:15px;line-height:1.6;color:#4b5563;">
			Status zgłoszenia <strong>{html.escape(ticket_number)}</strong> został zmieniony na: <strong>{html.escape(new_status)}</strong>.
			</p>
		"""
		return await self.send_and_log(
			recipient=recipient_email,
			email_type="ticket_status_changed",
			subject=f"Zmiana statusu zgłoszenia {ticket_number}",
			body_html=_wrap_html(f"Status zgłoszenia {ticket_number}", body),
		)
