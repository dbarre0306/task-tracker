from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.persistence.tables import password_credentials, refresh_tokens
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the auth module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(PasswordCredential, password_credentials)
    mapper_registry.map_imperatively(RefreshToken, refresh_tokens)
