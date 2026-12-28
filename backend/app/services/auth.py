from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, read_token, verify_password
from app.models import HealthProfile, User
from app.schemas.auth import LoginRequest, RegisterRequest, UserRead


class EmailTakenError(Exception):
    pass


def to_user_read(user: User) -> UserRead:
    return UserRead(id=user.id, email=user.email, full_name=user.full_name, profile_complete=user.profile.is_complete)


def register_user(db: Session, data: RegisterRequest) -> User:
    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password.get_secret_value()),
        profile=HealthProfile(),
    )
    db.add(user)
    try:
        # The database's unique rule decides, so two sign-ups at once cannot both win.
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmailTakenError from exc
    return user


def authenticate(db: Session, data: LoginRequest) -> User | None:
    user = db.scalar(select(User).where(User.email == data.email))
    valid = verify_password(data.password.get_secret_value(), user.password_hash if user else None)
    return user if user and valid and user.is_active else None


def user_from_token(db: Session, token: str | None) -> User | None:
    claims = read_token(token) if token else None
    if not claims:
        return None
    user = db.get(User, claims[0])
    return user if user and user.is_active and user.token_version == claims[1] else None


def change_password(db: Session, user: User, new_password: str) -> None:
    """Also raises the session version, so a stolen login stops working."""
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    db.commit()


def delete_account(db: Session, user: User) -> None:
    # The database removes the profile, reports, plans, chats and logs with the person.
    db.execute(delete(User).where(User.id == user.id))
    db.commit()


def end_sessions(db: Session, user: User) -> None:
    db.execute(update(User).where(User.id == user.id).values(token_version=User.token_version + 1))
    db.commit()
