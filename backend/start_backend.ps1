# PowerShell script to start backend with environment variables
$env:DB_NAME = "mentor_db"
$env:DB_USER = "admin_database"
$env:DB_PASSWORD = "R76s85l04u13@"
$env:DB_HOST = "localhost"
$env:DB_PORT = "5432"
cd "d:/ai based smart mentor/backend"
& "d:/ai based smart mentor/.venv/Scripts/python.exe" app.py
