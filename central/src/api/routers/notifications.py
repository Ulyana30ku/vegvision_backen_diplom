from fastapi import APIRouter, Depends

from src.dependencies import get_current_user
from src.schemas.notification import NotificationResponse
from src.schemas.user import UserRead
from src.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/my", response_model=list[NotificationResponse])
def get_my_notifications(current_user: UserRead = Depends(get_current_user)):
    return NotificationService.get_notifications_by_user(current_user.id)