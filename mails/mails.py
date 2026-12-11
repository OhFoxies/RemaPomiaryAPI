import html

from fastapi_mail import FastMail, MessageSchema, MessageType
from pydantic import NameEmail

from core.config import settings
from mails.mail_service import conf
from mails.mail_template import footer, header
from models.pending_registration import PendingRegistration

VERIFICATION_BASE_URL = settings.VERIFICATION_BASE_URL


async def verification_code_mail(
	code: str,
	pending_registration: PendingRegistration,
	link_token: str,
) -> None:
	company_name = html.escape(pending_registration.company_name)
	verify_url = f"{VERIFICATION_BASE_URL}/registration/verify/{link_token}"

	mail_content = f"""{header()}
			<tr>
			<td class="mobile-pad" style="padding: 36px 40px;">
				<h1 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 700; color: #111827;">
				Potwierdź swój adres e-mail
				</h1>
				<p style="margin: 0 0 24px 0; font-size: 15px; line-height: 1.6; color: #4b5563;">
				Cześć {company_name},<br>
				aby dokończyć rejestrację w RemaPomiary, kliknij poniższy przycisk
				albo przepisz kod na stronie.
				</p>

				<!-- PRZYCISK: weryfikacja tokenem z linku -->
				<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin: 24px 0;">
				<tr>
					<td align="center">
					<a href="{verify_url}"
						style="display: inline-block; background-color: #2563eb; color: #ffffff;
								padding: 14px 26px; border-radius: 8px; text-decoration: none;
								font-size: 15px; font-weight: 600;">
						Potwierdź konto
					</a>
					</td>
				</tr>
				</table>

				<p style="margin: 0 0 16px 0; font-size: 13px; line-height: 1.6; color: #6b7280;">
				Jeśli przycisk nie działa, skopiuj ten link do przeglądarki:<br>
				<a href="{verify_url}" style="color: #2563eb; word-break: break-all;">{verify_url}</a>
				</p>

				<!-- KOD: weryfikacja kodem + tymczasowym JWT -->
				<p style="margin: 24px 0 12px 0; font-size: 14px; line-height: 1.6; color: #4b5563;">
				Alternatywnie wpisz poniższy kod na stronie:
				</p>
				<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin: 0 0 24px 0;">
				<tr>
					<td align="center" style="background-color: #f9fafb; border: 2px dashed #d1d5db; border-radius: 8px; padding: 22px 16px;">
					<span class="code-text" style="font-family: 'Courier New', Courier, monospace; font-size: 34px; font-weight: 700; letter-spacing: 8px; color: #111827; display: inline-block;">
						{code}
					</span>
					</td>
				</tr>
				</table>

				<p style="margin: 0; font-size: 14px; line-height: 1.6; color: #6b7280;">
				Kod i link są ważne przez <strong>30 minut</strong>. Jeśli to nie Ty zakładałeś konta,
				po prostu zignoruj tę wiadomość.
				</p>
			</td>
			</tr>
		{footer()}
	"""

	message = MessageSchema(
		subject="Potwierdź rejestrację - RemaPomiary",
		body=mail_content,
		recipients=[NameEmail(pending_registration.company_name, pending_registration.email)],
		subtype=MessageType.html,
	)

	mf = FastMail(config=conf)
	await mf.send_message(message)
