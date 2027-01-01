# Docker setup and troubleshooting

Docker is used by generated projects for their local PostgreSQL/pgvector
service. Mastaba's CLI and its tests do not require Docker. Install Docker
Desktop on Windows or macOS, or Docker Engine with the Compose plugin on Linux;
on WSL, use a Docker setup that exposes the Docker daemon to the WSL
distribution. Confirm the daemon and Compose plugin are available:

~~~sh
docker version
docker compose version
~~~

From the generated project root, create the local environment file and set a
private `POSTGRES_PASSWORD` value. The generated README also asks for an
`API_KEY` of at least 32 characters. These settings are local development
values; do not commit `.env`.

Windows PowerShell:

~~~powershell
Copy-Item .env.example .env
~~~

Linux / WSL / macOS:

~~~sh
cp .env.example .env
~~~

Start and inspect the database service:

~~~sh
docker compose up -d db
docker compose ps
docker compose logs db
~~~

The generated Compose file maps PostgreSQL to port 5432 and stores its data in
the `postgres_data` named volume. Stop the service with:

~~~sh
docker compose down
~~~

This keeps the named volume. To remove the database data as well, use
`docker compose down --volumes` only when you intend to discard it.

## Troubleshooting

- **Cannot connect to the Docker daemon:** start Docker Desktop or the Linux
  daemon, check `docker version`, and on WSL check that the selected WSL
  distribution can reach Docker Desktop.
- **Compose reports `POSTGRES_PASSWORD` is unset:** create `.env` from
  `.env.example` and set `POSTGRES_PASSWORD` there. Compose reads `.env` from
  the project directory.
- **Port 5432 is already allocated:** stop the other PostgreSQL service or
  change the host side of the `ports` mapping in `compose.yaml`, then use that
  port in the generated project's `DATABASE_URL`.
- **The database is still starting:** inspect `docker compose logs db`, wait
  until PostgreSQL accepts connections, then retry the migration command shown
  in the generated README: `uv run alembic upgrade head`.
- **Tests fail without Docker:** generated tests are designed to use a test
  environment and fakes. Run `uv run pytest` from the generated project root
  and inspect the first failing test; Docker is needed for the local database,
  not for this test command.
