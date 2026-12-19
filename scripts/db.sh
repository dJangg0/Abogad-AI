#!/usr/bin/env bash
# Start the Postgres container and wait until it accepts connections.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! docker info >/dev/null 2>&1; then
  echo "Docker isn't responding. Open Docker Desktop and wait for 'Engine running', then try again."
  echo "If it's open but stuck: quit it, run 'pkill -f com.docker', then open it again."
  exit 1
fi

docker compose up -d db

# Check over TCP: during first-start init, Postgres only listens on its socket,
# so this stays false until the migrations have run and the real server is up.
printf "Waiting for the database"
for _ in $(seq 1 60); do
  if docker compose exec -T db pg_isready -h 127.0.0.1 -U postgres -d abogad_ai >/dev/null 2>&1; then
    echo " ready (localhost:5442)."
    # Migrations only run automatically on an empty volume. A volume created under an
    # older database name has no abogad_ai database, so create it and migrate here.
    if ! docker compose exec -T db psql -U postgres -Atc "SELECT 1 FROM pg_database WHERE datname = 'abogad_ai'" | grep -q 1; then
      echo "Database abogad_ai is missing in this volume. Creating it and applying migrations."
      docker compose exec -T db createdb -U postgres abogad_ai
      for f in backend/migrations/*.sql; do
        docker compose exec -T db psql -q -v ON_ERROR_STOP=1 -U postgres -d abogad_ai < "$f"
      done
      echo "Done. Load the laws with: make data"
    fi
    exit 0
  fi
  printf "."
  sleep 1
done
echo
echo "The database didn't become ready within 60 seconds. See: docker compose logs db"
exit 1
