"""Import every model here so Alembic can see it."""

from app.models.user import User

__all__ = ["User"]
