#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
ENV_FILE="${1:-$ROOT/infra/.env.local}"
JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@17}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing environment file: $ENV_FILE" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

export JAVA_HOME
export PATH="$JAVA_HOME/bin:$PATH"
exec java -jar "$ROOT/bootstrap/target/bootstrap-0.0.1-SNAPSHOT.jar" --spring.profiles.active=local
