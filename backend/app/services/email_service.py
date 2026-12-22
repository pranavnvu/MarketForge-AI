"""Password reset email delivery via Resend API or SMTP."""

import smtplib
from email.message import EmailMessage

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def send_password_reset_email(to_email: str, user_name: str, raw_token: str) -> bool:
    """Send a password reset email. Returns True if delivered remotely, False otherwise."""
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
    subject = "Reset your MarketForge AI password"
    html_body = (
        f"<div style='font-family:Inter,Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;'>"
        f"<h2>Reset your password</h2>"
        f"<p>Hi {user_name},</p>"
        f"<p>We received a request to reset your MarketForge AI password. "
        f"This link expires in {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes.</p>"
        f"<p style='margin:24px 0;'>"
        f"<a href='{reset_url}' style='background:#6366f1;color:#fff;padding:12px 20px;"
        f"border-radius:8px;text-decoration:none;font-weight:600;'>Reset Password</a></p>"
        f"<p style='color:#64748b;font-size:13px;'>If you did not request this change, you can safely ignore this email.</p>"
        f"</div>"
    )
    text_body = (
        f"Hi {user_name},\n\n"
        f"Reset your MarketForge AI password using this link "
        f"(valid for {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes):\n{reset_url}\n\n"
        "If you did not request this, ignore this email."
    )

    # Option 1: Resend REST API
    if settings.RESEND_API_KEY:
        try:
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                json={
                    "from": settings.EMAIL_FROM,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                    "text": text_body,
                },
                timeout=10.0,
            )
            if response.status_code < 300:
                logger.info("Password reset email sent via Resend to %s", to_email)
                return True
            logger.error("Resend API error (%s): %s", response.status_code, response.text)
        except Exception as exc:
            logger.error("Failed to send reset email via Resend: %s", exc)

    # Option 2: SMTP
    if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email
            msg.set_content(text_body)
            msg.add_alternative(html_body, subtype="html")

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            logger.info("Password reset email sent via SMTP to %s", to_email)
            return True
        except Exception as exc:
            logger.error("Failed to send reset email via SMTP: %s", exc)

    logger.info(
        "Email provider not configured; password reset link for %s: %s",
        to_email,
        reset_url,
    )
    return False
