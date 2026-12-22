#!/usr/bin/env bash
# Run Alembic migrations — used in Docker startup
set -e

echo "Running database migrations..."
cd /app
alembic upgrade head
echo "Migrations complete."
