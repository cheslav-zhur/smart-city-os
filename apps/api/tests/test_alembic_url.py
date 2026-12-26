from alembic.config import Config

from app.settings import alembic_config_url


def test_alembic_config_url_doubles_percent() -> None:
    raw = "postgresql+psycopg://city:p%40ss@db:5432/city"
    escaped = alembic_config_url(raw)
    assert escaped == "postgresql+psycopg://city:p%%40ss@db:5432/city"

    cfg = Config()
    cfg.set_main_option("sqlalchemy.url", escaped)
    assert cfg.get_main_option("sqlalchemy.url") == raw
