from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from passlib.context import CryptContext

from app.settings.backend_config import get_settings

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


class Encrypter:
    """Security helpers for hashing."""

    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return pwd_context.verify(password, password_hash)


class JwtHandler:
    """JWT creation and validation helpers."""

    @staticmethod
    def create_access_token(subject: str) -> str:
        settings = get_settings()
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_exp_minutes
        )
        payload: dict[str, Any] = {settings.jwt_id_field: subject, "exp": expire}
        return jwt.encode(
            payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
        )

    @staticmethod
    def create_game_token(subject: str, run_id: str) -> str:
        settings = get_settings()
        expire = datetime.now(timezone.utc) + timedelta(
            seconds=settings.game_token_exp_seconds
        )
        payload: dict[str, Any] = {
            settings.jwt_id_field: subject,
            "run_id": run_id,
            "exp": expire,
        }
        return jwt.encode(
            payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
        )

    @staticmethod
    def decode_access_token(token: str) -> dict[str, Any]:
        settings = get_settings()
        return jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
