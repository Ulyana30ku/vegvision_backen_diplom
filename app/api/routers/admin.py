from fastapi import APIRouter, Depends

from app.dependencies import require_admin
from app.schemas.user import UserRead
from app.services.user_service import UserService

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[UserRead])
def list_users():
    return UserService.get_users()