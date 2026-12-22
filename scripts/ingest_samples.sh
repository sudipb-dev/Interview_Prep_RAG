#!/usr/bin/env bash
# Ingest sample documents into the knowledge base.
# Run this after the application is started with docker-compose up.

set -e

BASE_URL="${1:-http://localhost:8000}"
SAMPLE_DIR="./sample-data"

echo "Ingesting sample documents from ${SAMPLE_DIR}..."
echo "Backend URL: ${BASE_URL}"
echo ""

for file in "${SAMPLE_DIR}"/*.md; do
  if [ -f "$file" ]; then
    filename=$(basename "$file")
    echo "Uploading: ${filename}"
    response=$(curl -s -X POST \
      "${BASE_URL}/api/v1/documents/upload" \
      -F "file=@${file}" \
      -H "Accept: application/json")
    echo "Response: ${response}"
    echo ""
  fi
done

echo "Sample ingestion complete."
echo "Visit http://localhost:3000 to start asking questions."
