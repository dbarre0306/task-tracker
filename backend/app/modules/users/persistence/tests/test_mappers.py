from app.modules.users.persistence.mappers import start_mappers


def test_start_mappers_is_idempotent() -> None:
    start_mappers()
    start_mappers()
