#!/usr/bin/env bash
# WARNING: Destructive! Resets the database and vector store.
# Only use during development.

echo "WARNING: This will delete all indexed documents and conversations."
read -p "Are you sure? (yes/N): " confirm

if [ "$confirm" == "yes" ]; then
  echo "Resetting services..."
  docker-compose down -v
  echo "Volumes removed. Run 'docker-compose up' to start fresh."
else
  echo "Reset cancelled."
fi
