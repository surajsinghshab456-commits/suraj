from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Notification, User


logger = logging.getLogger(__name__)


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    link_url: Optional[str] = None,
    send_email: bool = False,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link_url=link_url,
    )
    db.add(notif)

    if send_email:
        _send_optional_email(db, user_id=user_id, subject=title, body=message)

    return notif


def notify_roles(
    db: Session,
    *,
    roles: list[str],
    title: str,
    message: str,
    category: str = "system",
    link_url: Optional[str] = None,
) -> None:
    users = db.query(User).filter(User.role.in_(roles), User.is_active.is_(True)).all()
    for user in users:
        create_notification(
            db,
            user_id=user.id,
            title=title,
            message=message,
            category=category,
            link_url=link_url,
        )


def _send_optional_email(db: Session, *, user_id: int, subject: str, body: str) -> None:
    settings = get_settings()
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        return

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.email:
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = f"[LoanWise AI] {subject}"
        msg["From"] = settings.SMTP_FROM
        msg["To"] = user.email
        msg.set_content(body)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=5) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:
        logger.warning("Optional SMTP notification skipped/failed: %s", exc)
