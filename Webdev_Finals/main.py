from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from sqlmodel import Session, SQLModel, select

from auth import create_token, current_user, password_hash
from database import Comment, Post, User, engine, get_session

SQLModel.metadata.create_all(engine)

app = FastAPI(title="AlaWabalo API")

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Signup(BaseModel):
	username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
	password: str = Field(min_length=8, max_length=100)
	display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class Login(BaseModel):
	username: str
	password: str


class NewPost(BaseModel):
	topic: Short
	title: Short
	body: str = Field(default="", max_length=1000)


class NewComment(BaseModel):
	text: Text


def public_user(user: User):
	return {"id": user.id, "username": user.username, "display_name": user.display_name, "created": user.created}


def post_data(post: Post, session: Session):
	comments = session.exec(select(Comment).where(Comment.post_id == post.id)).all()
	author = session.get(User, post.user_id)
	return {**post.model_dump(), "username": author.username, "comment_count": len(comments)}


def find_post(post_id: int, session: Session):
	post = session.get(Post, post_id)
	if post is None:
		raise HTTPException(status_code=404, detail="Post not found.")
	return post


@app.post("/api/signup", status_code=201, tags=["Authentication"])
def signup(data: Signup, session: Session = Depends(get_session)):
	username = data.username.lower()
	if session.exec(select(User).where(User.username == username)).first():
		raise HTTPException(status_code=409, detail="That username is already taken.")
	user = User(username=username, display_name=data.display_name, password_hash=password_hash.hash(data.password))
	session.add(user)
	session.commit()
	session.refresh(user)
	return {"token": create_token(user.id)}


@app.post("/api/login", tags=["Authentication"])
def login(data: Login, session: Session = Depends(get_session)):
	user = session.exec(select(User).where(User.username == data.username.lower())).first()
	if user is None or not password_hash.verify(data.password, user.password_hash):
		raise HTTPException(status_code=401, detail="Wrong username or password.")
	return {"token": create_token(user.id)}


@app.get("/api/me", tags=["Users"])
def me(user: User = Depends(current_user)):
	return public_user(user)


@app.get("/api/users/{username}", tags=["Users"])
def profile(username: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
	target = session.exec(select(User).where(User.username == username.lower())).first()
	if target is None:
		raise HTTPException(status_code=404, detail="User not found.")
	posts = session.exec(select(Post).where(Post.user_id == target.id).order_by(Post.id.desc())).all()
	return {**public_user(target), "posts": [post_data(p, session) for p in posts]}


@app.get("/api/posts", tags=["Posts"])
def list_posts(user: User = Depends(current_user), session: Session = Depends(get_session)):
	posts = session.exec(select(Post).order_by(Post.id.desc())).all()
	return [post_data(p, session) for p in posts]


@app.post("/api/posts", status_code=201, tags=["Posts"])
def create_post(data: NewPost, user: User = Depends(current_user), session: Session = Depends(get_session)):
	post = Post(user_id=user.id, **data.model_dump())
	session.add(post)
	session.commit()
	session.refresh(post)
	return post_data(post, session)


@app.get("/api/posts/{post_id}", tags=["Posts"])
def get_post(post_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
	post = find_post(post_id, session)
	rows = session.exec(select(Comment).where(Comment.post_id == post_id).order_by(Comment.id)).all()
	comments = [{**c.model_dump(), "username": session.get(User, c.user_id).username} for c in rows]
	return {**post_data(post, session), "comments": comments}


@app.delete("/api/posts/{post_id}", tags=["Posts"])
def delete_post(post_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
	post = find_post(post_id, session)
	if post.user_id != user.id:
		raise HTTPException(status_code=403, detail="You can only delete your own posts.")
	for comment in session.exec(select(Comment).where(Comment.post_id == post_id)).all():
		session.delete(comment)
	session.delete(post)
	session.commit()
	return {"message": "Post deleted."}


@app.post("/api/posts/{post_id}/comments", status_code=201, tags=["Comments"])
def create_comment(post_id: int, data: NewComment, user: User = Depends(current_user), session: Session = Depends(get_session)):
	find_post(post_id, session)
	session.add(Comment(post_id=post_id, user_id=user.id, text=data.text))
	session.commit()
	return {"message": "Comment added."}


@app.delete("/api/comments/{comment_id}", tags=["Comments"])
def delete_comment(comment_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
	comment = session.get(Comment, comment_id)
	if comment is None:
		raise HTTPException(status_code=404, detail="Comment not found.")
	if comment.user_id != user.id:
		raise HTTPException(status_code=403, detail="You can only delete your own comments.")
	session.delete(comment)
	session.commit()
	return {"message": "Comment deleted."}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
