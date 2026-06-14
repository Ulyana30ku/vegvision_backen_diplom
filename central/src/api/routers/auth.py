from fastapi import APIRouter, Depends

from src.dependencies import get_current_user
from src.schemas.auth import LoginRequest, TokenResponse
from src.schemas.user import UserRead
from src.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    return AuthService.login(payload.email, payload.password)


@router.get("/me", response_model=UserRead)
def me(current_user: UserRead = Depends(get_current_user)):
    return current_user