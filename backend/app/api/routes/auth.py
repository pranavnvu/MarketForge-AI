"""Authentication REST endpoints (/api/auth/*)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    register_user,
    request_password_reset,
    reset_password_with_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user, token = register_user(db, payload.name, payload.email, payload.password)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user, token = authenticate_user(db, payload.email, payload.password)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/logout", response_model=MessageResponse)
def logout(_current_user: User = Depends(get_current_user)):
    # Stateless JWT logout: client discards the stored token.
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.put("/me", response_model=UserResponse)
def update_me(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.name = payload.name.strip()
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    preview_token = request_password_reset(db, payload.email)
    return MessageResponse(
        message="If an account matches that email, password reset instructions have been sent.",
        reset_token_preview=preview_token,
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    reset_password_with_token(db, payload.token, payload.new_password)
    return MessageResponse(message="Password has been reset successfully. You can now sign in.")
