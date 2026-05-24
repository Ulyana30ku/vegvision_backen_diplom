from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.schemas.notification import NotificationResponse
from app.schemas.user import UserRead
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/my", response_model=list[NotificationResponse])
def get_my_notifications(current_user: UserRead = Depends(get_current_user)):
    return NotificationService.get_notifications_by_user(current_user.id)