"""Authentication service for registration, login, and password resets."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.models.entities import PasswordResetToken, User
from app.services.email_service import send_password_reset_email


def register_user(db: Session, name: str, email: str, password: str) -> tuple[User, str]:
    """Create a new user account and return (user, access_token)."""
    normalized_email = email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=name.strip(),
        email=normalized_email,
        hashed_password=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return user, token


def authenticate_user(db: Session, email: str, password: str) -> tuple[User, str]:
    """Validate credentials and return (user, access_token)."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(subject=user.id, extra_claims={"email": user.email})
    return user, token


def request_password_reset(db: Session, email: str) -> str | None:
    """Create a hashed reset token and dispatch email.

    Returns the raw token only in DEBUG mode when no email provider is configured,
    enabling local development testing without exposing tokens in production.
    """
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        return None

    raw_token, token_hash = generate_reset_token()
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.RESET_TOKEN_EXPIRE_MINUTES
    )
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        used=False,
    )
    db.add(record)
    db.commit()

    delivered = send_password_reset_email(user.email, user.name, raw_token)
    if not delivered and settings.DEBUG:
        return raw_token
    return None


def reset_password_with_token(db: Session, raw_token: str, new_password: str) -> None:
    """Validate a password reset token and update the user's password."""
    token_hash = hash_reset_token(raw_token.strip())
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    now = datetime.now(timezone.utc)
    if record is None or record.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already-used password reset token.",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated user account not found.",
        )

    user.hashed_password = hash_password(new_password)
    record.used = True
    db.commit()
