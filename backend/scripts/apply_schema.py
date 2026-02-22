from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from database import execute

schema_path = Path(__file__).resolve().parents[1] / "schema.sql"

schema_sql = schema_path.read_text(encoding="utf-8")

# Split on semicolons to avoid psycopg2 multi-statement issues.
for statement in schema_sql.split(";"):
    stmt = statement.strip()
    if stmt:
        execute(stmt)

print("Schema applied")
