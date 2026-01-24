from typing import Any

import jwt

from app.settings import GameServerSettings


class InvalidGameTokenError(ValueError):
    """Raised when a game token is invalid or does not match expectations."""


class GameTokenValidator:
    """Validate and decode game tokens."""

    JWT_ID_FIELD = "sub"
    JWT_RUN_FIELD = "run_id"

    def __init__(self, settings: GameServerSettings) -> None:
        self._settings = settings

    def decode(self, token: str) -> dict[str, Any]:
        """Decode a JWT using the configured secret."""
        try:
            return jwt.decode(
                token,
                self._settings.jwt_secret,
                algorithms=[self._settings.jwt_algorithm],
            )
        except jwt.PyJWTError as exc:
            raise InvalidGameTokenError("Invalid token") from exc

    def validate(self, token: str, expected_run_id: str) -> str:
        """Validate the token and return the player/user id."""
        payload = self.decode(token)
        run_id = payload.get(self.JWT_RUN_FIELD)
        if run_id != expected_run_id:
            raise InvalidGameTokenError("Run id does not match token")
        user_id = payload.get(self.JWT_ID_FIELD)
        if not user_id:
            raise InvalidGameTokenError("Token missing subject")
        return str(user_id)
