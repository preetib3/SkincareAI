
"""Secure server-side authentication session management."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from database.db import get_session
from database.models import AuthSession, User


def _utc_now():
    """Return UTC time as a naive datetime for SQLite compatibility."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_auth_session(user_id: int) -> str:
    """Create a random session token and store only its hash."""
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    db = get_session()
    try:
        record = AuthSession(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=_utc_now() + timedelta(days=7),
        )
        db.add(record)
        db.commit()
        return token
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def validate_auth_session(token: str):
    """Validate a token and return its user, or None."""
    if not token:
        return None

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    db = get_session()
    try:
        record = (
            db.query(AuthSession)
            .filter(AuthSession.token_hash == token_hash)
            .first()
        )

        if record is None or record.expires_at <= _utc_now():
            return None

        return db.query(User).filter(User.id == record.user_id).first()
    finally:
        db.close()


def revoke_auth_session(token: str) -> None:
    """Invalidate a session token."""
    if not token:
        return

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    db = get_session()
    try:
        db.query(AuthSession).filter(
            AuthSession.token_hash == token_hash
        ).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
