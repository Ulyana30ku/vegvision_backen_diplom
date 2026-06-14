from fastapi import APIRouter, Depends

from src.dependencies import get_current_user, require_admin
from src.schemas.user import UserCreate, UserRead
from src.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserRead, dependencies=[Depends(require_admin)])
def create_user(user: UserCreate):
    return UserService.create_user(user)


@router.get("/me", response_model=UserRead)
def get_my_profile(current_user: UserRead = Depends(get_current_user)):
    return current_user