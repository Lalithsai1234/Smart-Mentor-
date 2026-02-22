# AI Based Smart Mentor

Project scaffold with a Flask backend and React frontend for the Smart Mentor demo.

## Role-based login (Flask)
- Database schema: run [backend/schema.sql](backend/schema.sql) in PostgreSQL.
- First-time setup: call `POST /bootstrap-admin` once to create the first admin.
- Create users via `POST /admin/create-user` (admin role required).
- Login via `POST /login` to receive an auth token used by role-protected routes.
- Tokens are stored in memory for the demo and reset on server restart.

## Frontend
- React routing uses `react-router-dom`.
- Install the dependency inside [frontend/smart-mentor-ui](frontend/smart-mentor-ui):
	`npm install react-router-dom`
