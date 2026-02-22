import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from auth import hash_password
from database import execute, fetch_one

USERNAME = "prasad"
PASSWORD = "prasad123"

existing = fetch_one("SELECT user_id FROM users WHERE username = %s", (USERNAME,))
if existing:
    print("User already exists:", existing["user_id"])
else:
    row = execute(
        "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'admin') RETURNING user_id",
        (USERNAME, hash_password(PASSWORD)),
    )
    print("Created admin user_id:", row["user_id"])
