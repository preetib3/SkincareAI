"""
Authentication service: registration, login and password handling.
Passwords are hashed with bcrypt. Plain-text passwords are never stored.
"""

from datetime import datetime, timezone
from typing import Optional, Tuple

import bcrypt
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from config.settings import BCRYPT_ROUNDS
from database.models import User


MIN_PASSWORD_LENGTH = 6

# bcrypt uses at most 72 bytes of a password. Longer passwords are rejected
# rather than truncated, so two different passwords never share a hash.
MAX_PASSWORD_BYTES = 72


def validate_password_length(password: str) -> Optional[str]:
    """
    Return an error message if the password length is not allowed.

    Returns None when the password is acceptable. Length is checked in
    bytes for the upper limit, because bcrypt counts bytes, not characters.
    """

    if len(password) < MIN_PASSWORD_LENGTH:
        return (
            f"Password must be at least {MIN_PASSWORD_LENGTH} "
            "characters long."
        )

    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        return (
            f"Password is too long. Use at most {MAX_PASSWORD_BYTES} bytes. "
            "Most letters and digits count as one byte each, but accented "
            "letters, symbols and emoji can count as two to four bytes."
        )

    return None


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Return True if the plain-text password matches the stored hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def register_user(
    session: Session,
    email: str,
    password: str,
    full_name: str,
) -> Tuple[bool, str, Optional[User]]:
    """
    Create a new user.

    Returns:
        (success, message, user_or_None)
    """
    email = email.strip().lower()
    full_name = full_name.strip()

    if not email or not password or not full_name:
        return False, "Email, password and full name are required.", None

    password_error = validate_password_length(password)

    if password_error:
        return False, password_error, None

    # Check for existing email first (clearer error than IntegrityError)
    existing = session.query(User).filter(User.email == email).first()
    if existing:
        return False, "An account with this email already exists.", None

    try:
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return True, "Registration successful. You can now log in.", user
    except ValueError:
        session.rollback()
        return False, "This password could not be processed. Please choose another.", None
    except IntegrityError:
        session.rollback()
        return False, "An account with this email already exists.", None
    except SQLAlchemyError as exc:
        session.rollback()
        return False, f"Database error during registration: {exc}", None


def authenticate_user(
    session: Session,
    email: str,
    password: str,
) -> Tuple[bool, str, Optional[User]]:
    """
    Verify credentials and update last_login on success.

    Returns:
        (success, message, user_or_None)
    """
    email = email.strip().lower()

    if not email or not password:
        return False, "Email and password are required.", None

    try:
        user = session.query(User).filter(User.email == email).first()
        if user is None:
            return False, "Invalid email or password.", None

        if not verify_password(password, user.password_hash):
            return False, "Invalid email or password.", None

        user.last_login = datetime.now(timezone.utc)
        session.commit()
        session.refresh(user)
        return True, "Login successful.", user
    except SQLAlchemyError as exc:
        session.rollback()
        return False, f"Database error during login: {exc}", None


def get_user_by_id(session: Session, user_id: int) -> Optional[User]:
    """Fetch a user by primary key. Returns None if not found."""
    try:
        return session.query(User).filter(User.id == user_id).first()
    except SQLAlchemyError:
        return None