# AlaWabalo (Finals)

A simple Reddit-style social app built with a FastAPI backend, SQLite database, and a plain HTML/CSS/JS frontend.

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the server:
   ```bash
   uvicorn main:app --reload
   ```
3. Open in your browser:
   - **App:** http://127.0.0.1:8000
   - **API Docs:** http://127.0.0.1:8000/docs

> Always use the link above. Don't open the HTML files directly or use Live Server.

## File Map

```text
AlaWabalo/
├── main.py              # API routes and serves the frontend
├── auth.py              # Password hashing (Argon2) and JWT tokens
├── database.py          # SQLite tables (User, Post, Comment)
├── requirements.txt     # Python packages to install
└── static/              # Frontend files
    ├── *.html           # App pages
    ├── style.css        # Styling
    ├── api.js           # Connects frontend to the backend API
    └── main.js          # Page logic
```

## How Login & Permissions Work

- **Login (Auth):** You sign up/log in and get a JWT token (valid for 60 minutes). Passwords are saved as secure hashes.
- **Guests:** Can only view Home, About, Login, and Signup.
- **Users:** Can view and create posts and comments.
- **Owners:** Only the author can delete their own post or comment (deleting a post deletes its comments).

## API Endpoints

| Method | Route | Login Needed? | What it does |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/signup` | No | Create an account |
| `POST` | `/api/login` | No | Log in & get a token |
| `GET` | `/api/me` | Yes | Get your account info |
| `GET` | `/api/users/{username}` | Yes | View a user profile & posts |
| `GET` | `/api/posts` | Yes | Get all posts |
| `POST` | `/api/posts` | Yes | Create a post |
| `GET` | `/api/posts/{id}` | Yes | Get one post with comments |
| `DELETE` | `/api/posts/{id}` | Owner only | Delete a post |
| `POST` | `/api/posts/{id}/comments` | Yes | Add a comment |
| `DELETE` | `/api/comments/{id}` | Owner only | Delete a comment |

## Testing the API

1. Send a `POST` request to `/api/signup` with:
   ```json
   {"username": "ana", "password": "password123", "display_name": "Ana"}
   ```
2. Copy the `token` from the response.
3. Paste it into **Authorize** in `/docs` (or choose **Bearer Token** in Postman).

## Note on Restarts
The server generates a new random secret key every time it restarts, which logs everyone out. To keep logins active, set a `SECRET_KEY` environment variable (at least 32 characters).
