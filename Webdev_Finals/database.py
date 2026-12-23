import time

from sqlmodel import Field, Session, SQLModel, create_engine

engine = create_engine("sqlite:///alawabalo.db", connect_args={"check_same_thread": False})


def now():
	return int(time.time() * 1000)


class User(SQLModel, table=True):
	id: int | None = Field(default=None, primary_key=True)
	username: str = Field(unique=True, index=True)
	display_name: str
	password_hash: str
	created: int = Field(default_factory=now)


class Post(SQLModel, table=True):
	id: int | None = Field(default=None, primary_key=True)
	user_id: int = Field(foreign_key="user.id")
	topic: str
	title: str
	body: str = ""
	created: int = Field(default_factory=now)


class Comment(SQLModel, table=True):
	id: int | None = Field(default=None, primary_key=True)
	post_id: int = Field(foreign_key="post.id")
	user_id: int = Field(foreign_key="user.id")
	text: str
	created: int = Field(default_factory=now)


def get_session():
	with Session(engine) as session:
		yield session
