# The database image (lab 3): the official PostgreSQL image plus our tables.
# Build it:  docker build -t coding-agent-db:local .
# The password is never in the image: Compose and Kubernetes pass POSTGRES_PASSWORD at run time.
FROM postgres:17-alpine
COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
EXPOSE 5432
HEALTHCHECK --interval=5s --timeout=3s --retries=10 CMD ["sh", "-c", "pg_isready -U \"$POSTGRES_USER\" -d \"$POSTGRES_DB\""]
