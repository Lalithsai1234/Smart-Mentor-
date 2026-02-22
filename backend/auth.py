import uuid
from functools import wraps

from flask import request
from werkzeug.security import check_password_hash, generate_password_hash

from database import fetch_one

TOKENS = {}


def hash_password(password):
    return generate_password_hash(password)


def authenticate(username, password):
    user = fetch_one(
        "SELECT user_id, username, password_hash, role FROM users WHERE username = %s",
        (username,),
    )
    if not user:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
    }


def issue_token(user):
    token = uuid.uuid4().hex
    TOKENS[token] = user
    return token


def get_current_user():
    auth_header = request.headers.get("Authorization", "")
    parts = auth_header.split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return TOKENS.get(parts[1])


def role_required(role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return {"error": "Unauthorized"}, 401
            if role and user["role"] != role:
                return {"error": "Unauthorized"}, 403
            return func(user, *args, **kwargs)

        return wrapper

    return decorator
