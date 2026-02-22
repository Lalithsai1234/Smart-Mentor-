import psycopg2
from psycopg2 import sql

import os


SUPERUSER = os.getenv("DB_SUPERUSER", "postgres")
SUPERPASS = os.getenv("DB_SUPERPASS", "postgres@123")
APP_USER = os.getenv("DB_APP_USER", "admin_database")
APP_PASS = os.getenv("DB_APP_PASS", "R76s85l04u13@")
DB_NAME = os.getenv("DB_NAME", "mentor_db")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")


def ensure_role(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_USER,))
        if cur.fetchone():
            cur.execute(sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD %s").format(sql.Identifier(APP_USER)), (APP_PASS,))
        else:
            cur.execute(
                sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD %s").format(sql.Identifier(APP_USER)),
                (APP_PASS,),
            )


def grant_db(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
        if not cur.fetchone():
            cur.execute(sql.SQL("CREATE DATABASE {}" ).format(sql.Identifier(DB_NAME)))
        cur.execute(
            sql.SQL("GRANT CONNECT, TEMPORARY ON DATABASE {} TO {}")
            .format(sql.Identifier(DB_NAME), sql.Identifier(APP_USER))
        )


def grant_schema(conn):
    with conn.cursor() as cur:
        cur.execute(
            sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}")
            .format(sql.Identifier(APP_USER))
        )
        cur.execute(
            sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}")
            .format(sql.Identifier(APP_USER))
        )
        cur.execute(
            sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}")
            .format(sql.Identifier(APP_USER))
        )
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
            ).format(sql.Identifier(APP_USER))
        )
        cur.execute(
            sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {}")
            .format(sql.Identifier(APP_USER))
        )


def main():
    admin_conn = psycopg2.connect(
        dbname="postgres",
        user=SUPERUSER,
        password=SUPERPASS,
        host=DB_HOST,
        port=DB_PORT,
    )
    admin_conn.autocommit = True
    ensure_role(admin_conn)
    grant_db(admin_conn)
    admin_conn.close()

    app_conn = psycopg2.connect(
        dbname=DB_NAME,
        user=SUPERUSER,
        password=SUPERPASS,
        host=DB_HOST,
        port=DB_PORT,
    )
    app_conn.autocommit = True
    grant_schema(app_conn)
    app_conn.close()

    print("DB user ready:", APP_USER)


if __name__ == "__main__":
    main()
