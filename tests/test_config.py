import pytest

from app.core.config import Settings


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("postgres://user:password@host/database", "postgresql+psycopg2://user:password@host/database"),
        ("postgresql://user:password@host/database", "postgresql+psycopg2://user:password@host/database"),
        ("postgresql+psycopg2://user:password@host/database", "postgresql+psycopg2://user:password@host/database"),
        ("sqlite://", "sqlite://"),
    ],
)
def test_sqlalchemy_database_url_selects_installed_driver(url: str, expected: str) -> None:
    assert Settings(DATABASE_URL=url).sqlalchemy_database_url == expected
