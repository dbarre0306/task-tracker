"""The only part of the users module other modules may import.

Import the data types and protocol from here; the FastAPI dependency lives in
`app.modules.users.api.dependencies` so that handlers and ports stay framework-free.
"""

from app.modules.users.api.protocol import UsersApi
from app.modules.users.api.types import UserInfo

__all__ = ["UserInfo", "UsersApi"]
