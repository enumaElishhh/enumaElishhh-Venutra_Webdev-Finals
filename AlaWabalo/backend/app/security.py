import hashlib
import os
import secrets
import time
from pathlib import Path

import jwt   # the PyJWT package
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlmodel import Session

from .database import get_session
from .models import RevokedToken, User

limiter = Limiter(key_func=get_remote_address, strategy="fixed-window",
                storage_uri="memory://", enabled=True)

bearer = HTTPBearer(auto_error=False)


ALGORITHM = "HS256"
TOKEN_MINUTES = 120
KEY_FILE = Path(__file__).resolve().parent.parent / "secret.key"


def load_secret_key():
    key = os.getenv("SECRET_KEY")
    if key:
        return key
    if not KEY_FILE.exists():
        KEY_FILE.write_text(secrets.token_hex(32))
    return KEY_FILE.read_text().strip()


SECRET_KEY = load_secret_key()



def make_salt():
    return secrets.token_hex(16)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


def make_token(user: User):
    now = int(time.time())
    payload = {
        "sub": str(user.id),            
        "iat": now,                     
        "exp": now + TOKEN_MINUTES * 60,  
        "jti": secrets.token_hex(16),   
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def read_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    session: Session = Depends(get_session),
) -> dict:
    error = HTTPException(status_code=401, detail="Please log in first.",
                        headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM],
                            options={"require": ["sub", "exp", "jti"]})
    except jwt.InvalidTokenError:
        raise error
    if session.get(RevokedToken, payload["jti"]):   
        raise error
    return payload


def get_current_user(payload: dict = Depends(read_token),
                    session: Session = Depends(get_session)) -> User:
    user = session.get(User, int(payload["sub"]))
    if user is None:   # the account was deleted
        raise HTTPException(status_code=401, detail="Please log in first.")
    return user
