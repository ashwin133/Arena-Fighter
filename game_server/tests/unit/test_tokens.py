import jwt
import pytest

from app.settings import GameServerSettings
from app.tokens import GameTokenValidator, InvalidGameTokenError


class TokenFactory:
    """Create JWTs for token validation tests."""

    @staticmethod
    def make_token(payload: dict[str, object]) -> str:
        settings = GameServerSettings()
        return jwt.encode(
            payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
        )


def test_validate_game_token_accepts_matching_run_id() -> None:
    settings = GameServerSettings()
    token = TokenFactory.make_token(
        {settings.jwt_id_field: "user-1", "run_id": "run-1"}
    )
    validator = GameTokenValidator(settings)
    assert validator.validate(token, "run-1") == "user-1"


def test_validate_game_token_rejects_wrong_run_id() -> None:
    settings = GameServerSettings()
    token = TokenFactory.make_token(
        {settings.jwt_id_field: "user-1", "run_id": "run-2"}
    )
    validator = GameTokenValidator(settings)
    with pytest.raises(InvalidGameTokenError):
        validator.validate(token, "run-1")
