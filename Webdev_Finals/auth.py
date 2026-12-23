import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlmodel import Session

from database import User, get_session

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
ALGORITHM = "HS256"

password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def create_token(user_id: int):
	expires = datetime.now(timezone.utc) + timedelta(minutes=60)
	return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def current_user(
	credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
	session: Session = Depends(get_session),
):
	error = HTTPException(status_code=401, detail="Please log in again.")
	if credentials is None:
		raise error
	try:
		data = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
	except jwt.InvalidTokenError:
		raise error
	user = session.get(User, int(data["sub"]))
	if user is None:
		raise error
	return user
