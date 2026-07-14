#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
ENV_FILE="${1:-$ROOT/infra/.env.local}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing environment file: $ENV_FILE" >&2
  echo "copy infra/env.example to infra/.env.local and replace placeholders" >&2
  exit 1
fi

docker compose \
  --env-file "$ENV_FILE" \
  -f "$ROOT/infra/docker-compose.local.yml" \
  up -d --build --wait
