from __future__ import annotations

from fastapi import HTTPException, status

from app.core.security import create_access_token, verify_password
from app.repositories.user_repository import UserRepository


class AuthService:
    @staticmethod
    def login(email: str, password: str) -> dict:
        user = UserRepository.get_user_by_email(email)
        if not user or not verify_password(password, user.get("password_hash")):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        if not user.get("is_active", True):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is inactive")

        token = create_access_token({"sub": str(user["id"]), "role": user.get("role", "user"), "email": user.get("email")})
        return {"access_token": token, "token_type": "bearer"}