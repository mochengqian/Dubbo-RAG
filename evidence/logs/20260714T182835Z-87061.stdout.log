#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
mkdir -p "$ROOT/evidence/commands" "$ROOT/evidence/logs"

start_iso="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
run_id="$(date -u +%Y%m%dT%H%M%SZ)-$$"
stdout_file="$ROOT/evidence/logs/${run_id}.stdout.log"
stderr_file="$ROOT/evidence/logs/${run_id}.stderr.log"

printf -v command_q '%q ' "$@"
command_q="${command_q% }"

set +e
"$@" > >(tee "$stdout_file") 2> >(tee "$stderr_file" >&2)
exit_code=$?
set -e

end_iso="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
git_sha="unavailable"
if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git_sha="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || printf 'unborn')"
fi

{
  printf 'START_UTC=%s\n' "$start_iso"
  printf 'END_UTC=%s\n' "$end_iso"
  printf 'EXIT_CODE=%s\n' "$exit_code"
  printf 'GIT_SHA=%s\n' "$git_sha"
  printf 'CWD=%s\n' "$ROOT"
  printf 'COMMAND=%s\n' "$command_q"
  printf 'STDOUT=%s\n' "${stdout_file#$ROOT/}"
  printf 'STDERR=%s\n' "${stderr_file#$ROOT/}"
  printf '%s\n' '---'
} >> "$ROOT/evidence/commands/execution.log"

exit "$exit_code"
