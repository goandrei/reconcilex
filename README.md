## Local development

1. Make sure Docker is installed. 
2. Copy `.env.example` to `.env` and replace the local database password.
   Generate `PROVIDER_CREDENTIALS_KEY` with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` before configuring a provider with credentials.
3. Run `docker compose up --build`.
4. Open the web client at <http://localhost:5173>, the API health endpoint at <http://localhost:8000/api/v1/health>, and generated API documentation at <http://localhost:8000/docs>.

The database migration service runs automatically before the API starts. To run migrations manually, use `docker compose run --rm migrate`.

## Backend tests

With Python 3.12 available, install `backend/requirements-dev.txt` in a virtual environment and run `pytest` from `backend`. The tests use an in-memory SQLite database and do not require Docker.

