# MODELS
# Each class with table=True is a table in the database.

import time
from typing import Optional

from sqlalchemy import Column, String, UniqueConstraint
from sqlmodel import Field, SQLModel


def now_ms():
    # Same as Date.now() in JavaScript (milliseconds).
    return int(time.time() * 1000)


class User(SQLModel, table=True):
    # A deleted id is never given to a new user, so an old token cannot open a new account.
    __table_args__ = {"sqlite_autoincrement": True}

    id: Optional[int] = Field(default=None, primary_key=True)
    # unique + NOCASE: "Juan" and "juan" cannot both exist
    username: str = Field(sa_column=Column(String(collation="NOCASE"), unique=True, nullable=False))
    display_name: str
    bio: str = ""
    is_private: bool = False
    salt: str            # random text mixed into the password before hashing
    password_hash: str   # we never store the real password
    created_at: int = Field(default_factory=now_ms)


class RevokedToken(SQLModel, table=True):
    # JWTs are not saved. Only the ids of logged-out tokens are, so they stop working.
    jti: str = Field(primary_key=True)


class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="user.id")
    topic: str
    title: str
    body: str = ""
    audience: str = "everyone"   # "everyone" or "me" (only the author sees it)
    created_at: int = Field(default_factory=now_ms)


class Vote(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("post_id", "user_id"),)   # one vote per person per post

    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id")
    user_id: int = Field(foreign_key="user.id")
    value: int           # 1 = upvote, -1 = downvote


class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id")
    author_id: int = Field(foreign_key="user.id")
    text: str
    created_at: int = Field(default_factory=now_ms)
