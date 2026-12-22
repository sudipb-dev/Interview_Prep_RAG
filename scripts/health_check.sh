#!/usr/bin/env bash
# Check health of all services.

BASE_URL="${1:-http://localhost:8000}"

echo "Checking application health..."
response=$(curl -s "${BASE_URL}/api/v1/health/ready")
echo "Health check: ${response}"
