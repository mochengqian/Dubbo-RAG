#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${RAG_BASE_URL:-http://127.0.0.1:9090/api/ragent}"
USERNAME="${RAG_SMOKE_USERNAME:-admin}"
PASSWORD="${RAG_SMOKE_PASSWORD:-admin}"

login_payload=$(python3 -c 'import json,sys; print(json.dumps({"username": sys.argv[1], "password": sys.argv[2]}))' "$USERNAME" "$PASSWORD")
token=$(curl -fsS -H 'Content-Type: application/json' -d "$login_payload" "$BASE_URL/auth/login" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["token"])')

curl -fsS -H "Authorization: $token" "$BASE_URL/rag/settings"
