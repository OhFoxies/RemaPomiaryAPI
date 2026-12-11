from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.email_log import EmailLog


class EmailLogRepository:
	def __init__(self, db: AsyncSession):
		self.db = db

	async def create(
		self,
		recipient: str,
		email_type: str,
		subject: str,
		body_html: str,
	) -> EmailLog:
		log = EmailLog(
			recipient=recipient,
			email_type=email_type,
			subject=subject,
			body_html=body_html,
			status="pending",
			attempts=0,
		)
		self.db.add(log)
		await self.db.commit()
		await self.db.refresh(log)
		return log

	async def get_by_id(self, log_id: int) -> EmailLog | None:
		stmt = select(EmailLog).where(EmailLog.id == log_id)
		return (await self.db.execute(stmt)).scalar_one_or_none()

	async def list_logs(
		self,
		status: str | None = None,
		skip: int = 0,
		limit: int = 100,
	) -> list[EmailLog]:
		stmt = select(EmailLog).order_by(EmailLog.created_at.desc())
		if status is not None:
			stmt = stmt.where(EmailLog.status == status)
		stmt = stmt.offset(skip).limit(limit)
		return list((await self.db.execute(stmt)).scalars().all())

	async def save(self, log: EmailLog) -> EmailLog:
		self.db.add(log)
		await self.db.commit()
		await self.db.refresh(log)
		return log
