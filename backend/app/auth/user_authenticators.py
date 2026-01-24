from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.encrypter import Encrypter, JwtHandler
from app.auth.schemas import UserLogin
from app.db.models.user import User
from app.db.setup_db import get_db
from app.settings.backend_config import get_settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


class UserAuthenticator:
    """User lookup and auth helpers."""

    @staticmethod
    async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def authenticate_user_login(db: AsyncSession, payload: UserLogin) -> User:
        user = await UserAuthenticator.get_user_by_email(db, payload.email)
        if user is None or not Encrypter.verify_password(
            payload.password, user.password_hash
        ):
            raise InvalidCredentialError()
        return user

    @staticmethod
    async def get_current_user(
        token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
    ) -> User:
        try:
            payload = JwtHandler.decode_access_token(token)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )

        settings = get_settings()
        user_id: str | None = payload.get(settings.jwt_id_field)
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
            )

        user = await UserAuthenticator.get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
            )
        return user


class InvalidCredentialError(Exception):
    """Raised when login credentials are invalid."""
