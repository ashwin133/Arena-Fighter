from app.settings.backend_config import get_settings


def test_settings_defaults_are_loaded() -> None:
    settings = get_settings()
    assert settings.database_url
    assert isinstance(settings.db_echo, bool)
