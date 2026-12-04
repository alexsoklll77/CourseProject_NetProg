from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User

hasher = PasswordHasher()
dummy_hash = hasher.hash('not-a-real-password')
basic = HTTPBasic()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def current_user(credentials: HTTPBasicCredentials = Depends(basic), db: Session = Depends(get_db)) -> User:
    user = db.scalar(select(User).where(User.username == credentials.username))
    valid = verify_password(credentials.password, user.password_hash if user else dummy_hash)
    if not user or not valid:
        raise HTTPException(401, 'Invalid credentials', headers={'WWW-Authenticate': 'Basic'})
    return user

