import os

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))


def get_connection():
	conn = psycopg2.connect(
		dbname=os.getenv("DB_NAME", "postgres"),
		user=os.getenv("DB_USER", "postgres"),
		password=os.getenv("DB_PASSWORD", "postgres@123"),
		host=os.getenv("DB_HOST", "localhost"),
		port=os.getenv("DB_PORT", "5432"),
	)
	conn.autocommit = True
	return conn


def fetch_one(query, params=()):
	with get_connection() as conn:
		with conn.cursor(cursor_factory=RealDictCursor) as cur:
			cur.execute(query, params)
			return cur.fetchone()


def fetch_all(query, params=()):
	with get_connection() as conn:
		with conn.cursor(cursor_factory=RealDictCursor) as cur:
			cur.execute(query, params)
			return cur.fetchall()


def execute(query, params=()):
	with get_connection() as conn:
		with conn.cursor(cursor_factory=RealDictCursor) as cur:
			cur.execute(query, params)
			if cur.description:
				return cur.fetchone()
			return None
