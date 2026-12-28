import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas.health import ReadinessRead

logger = logging.getLogger("vitamin_rush")


def check_readiness(db: Session) -> ReadinessRead:
    """Ready means the database answers and its migrations have been applied."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Readiness check failed: database unreachable")
        return ReadinessRead(status="unavailable", database="unreachable", schema_revision=None)
    try:
        revision = db.scalar(text("SELECT version_num FROM alembic_version"))
    except SQLAlchemyError:
        revision = None
    return ReadinessRead(
        status="ready" if revision else "unavailable", database="connected", schema_revision=revision
    )
