from pathlib import Path
import sys

# Add backend directory to sys.path to import database module
sys.path.append(str(Path(__file__).resolve().parents[1]))

from database import execute, fetch_one

def migrate():
    print("Checking if 'semester' column exists in 'marks' table...")
    
    # Check if column exists
    check_sql = """
    SELECT column_name 
    FROM information_schema.columns 
    WHERE table_name='marks' AND column_name='semester';
    """
    exists = fetch_one(check_sql)
    
    if not exists:
        print("Adding 'semester' column...")
        # Add column with default 1 for existing records
        execute("ALTER TABLE marks ADD COLUMN semester INTEGER DEFAULT 1")
        print("Column added successfully.")
    else:
        print("'semester' column already exists.")

if __name__ == "__main__":
    migrate()
