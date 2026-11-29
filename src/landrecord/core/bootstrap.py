"""First-run setup: create the initial admin account when the database has no users."""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from landrecord.config import settings
from landrecord.core.models import User
from landrecord.core.security import hash_password

log = logging.getLogger("landrecord")


def ensure_admin(db: Session) -> None:
    if db.execute(select(User.id).limit(1)).first() is not None:
        return
    db.add(User(
        email=settings.seed_admin_email,
        full_name="System administrator",
        password_hash=hash_password(settings.seed_admin_password),
        role="admin",
    ))
    db.commit()
    log.warning("Created initial admin %s. Change the seed password now.", settings.seed_admin_email)
