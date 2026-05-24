from app.db.pg_client import execute, fetch_all, fetch_one, insert_row


class UserRepository:
    TABLE = "users"

    @staticmethod
    def create_user(user_data: dict):
        return insert_row(UserRepository.TABLE, user_data)

    @staticmethod
    def get_users():
        return fetch_all(f"SELECT * FROM {UserRepository.TABLE} ORDER BY created_at DESC")

    @staticmethod
    def get_user_by_id(user_id: str):
        return fetch_one(f"SELECT * FROM {UserRepository.TABLE} WHERE id = %s", (user_id,))

    @staticmethod
    def get_user_by_email(email: str):
        return fetch_one(f"SELECT * FROM {UserRepository.TABLE} WHERE email = %s", (email,))

    @staticmethod
    def delete_user(user_id: str):
        execute(f"DELETE FROM {UserRepository.TABLE} WHERE id = %s", (user_id,))
        return {"deleted": True}