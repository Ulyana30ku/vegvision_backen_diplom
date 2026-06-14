from src.core.security import hash_password
from src.repositories.user_repository import UserRepository
from src.schemas.user import UserCreate, UserRead


class UserService:

    @staticmethod
    def create_user(user: UserCreate):
        user_data = user.model_dump(mode="json")
        user_data["password_hash"] = hash_password(user_data.pop("password"))
        record = UserRepository.create_user(user_data)
        return UserRead(**record)

    @staticmethod
    def get_users():
        return [UserRead(**item) for item in UserRepository.get_users()]

    @staticmethod
    def get_user_by_id(user_id: str):
        record = UserRepository.get_user_by_id(user_id)
        return UserRead(**record) if record else None

    @staticmethod
    def get_user_by_email(email: str):
        return UserRepository.get_user_by_email(email)

    @staticmethod
    def get_current_user(user_id: str):
        record = UserRepository.get_user_by_id(user_id)
        return UserRead(**record) if record else None

    @staticmethod
    def delete_user(user_id: str):
        return UserRepository.delete_user(user_id)