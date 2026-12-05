## Local development

1. Make sure Docker is installed. 
2. Copy `.env.example` to `.env` and replace the local database password.
3. Run `docker compose up --build`.
4. Open the web client at <http://localhost:5173>, the API health endpoint at <http://localhost:8000/api/v1/health>, and generated API documentation at <http://localhost:8000/docs>.

The database migration service runs automatically before the API starts. To run migrations manually, use `docker compose run --rm migrate`.

