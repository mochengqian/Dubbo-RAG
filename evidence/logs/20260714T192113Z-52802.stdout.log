#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
BASE_URL="${RAG_BASE_URL:-http://127.0.0.1:9090/api/ragent}"
USERNAME="${RAG_SMOKE_USERNAME:-admin}"
PASSWORD="${RAG_SMOKE_PASSWORD:-admin}"
SOURCE_FILE="${1:-$ROOT/scripts/dubbo/runtime/fixtures/dubbo-application-name.md}"

if [[ ! -f "$SOURCE_FILE" ]]; then
  echo "missing smoke source file: $SOURCE_FILE" >&2
  exit 1
fi

tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT

login_payload=$(python3 -c 'import json,sys; print(json.dumps({"username": sys.argv[1], "password": sys.argv[2]}))' "$USERNAME" "$PASSWORD")
token=$(curl -fsS -H 'Content-Type: application/json' -d "$login_payload" "$BASE_URL/auth/login" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["token"])')

suffix=$(date -u +%Y%m%d%H%M%S)
collection="dubbo_runtime_smoke_${suffix}"
kb_payload=$(python3 -c 'import json,sys; print(json.dumps({"name":"Dubbo Runtime Smoke " + sys.argv[1],"embeddingModel":"qwen3-embedding-local-0.6b","collectionName":sys.argv[2]}))' "$suffix" "$collection")
curl -fsS -H "Authorization: $token" -H 'Content-Type: application/json' \
  -d "$kb_payload" "$BASE_URL/knowledge-base" > "$tmp_dir/kb.json"
kb_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"])' "$tmp_dir/kb.json")

curl -fsS -H "Authorization: $token" \
  -F "file=@${SOURCE_FILE};type=text/markdown" \
  -F 'sourceType=file' \
  -F 'processMode=chunk' \
  -F 'chunkStrategy=fixed_size' \
  -F 'chunkConfig={"chunkSize":512,"overlapSize":64}' \
  "$BASE_URL/knowledge-base/$kb_id/docs/upload" > "$tmp_dir/document.json"
doc_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"]["id"])' "$tmp_dir/document.json")

chunk_payload=$(python3 -c 'import json,sys; print(json.dumps({"content":open(sys.argv[1]).read(),"index":0}))' "$SOURCE_FILE")
curl -fsS -H "Authorization: $token" -H 'Content-Type: application/json' \
  -d "$chunk_payload" "$BASE_URL/knowledge-base/docs/$doc_id/chunks" > "$tmp_dir/chunk.json"
chunk_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"]["id"])' "$tmp_dir/chunk.json")

question='How can I set the Dubbo application name with a JVM property, and what is the equivalent environment variable?'
curl -fsS --max-time 180 --get -H "Authorization: $token" \
  --data-urlencode "question=$question" \
  "$BASE_URL/rag/v3/chat" > "$tmp_dir/rag.sse"

python3 - "$tmp_dir" "$kb_id" "$doc_id" "$chunk_id" "$collection" "$question" <<'PY'
import json
import pathlib
import sys

tmp = pathlib.Path(sys.argv[1])
print(json.dumps({
    "knowledge_base_id": sys.argv[2],
    "document_id": sys.argv[3],
    "chunk_id": sys.argv[4],
    "collection": sys.argv[5],
    "question": sys.argv[6],
    "knowledge_base_response": json.loads((tmp / "kb.json").read_text()),
    "document_response": json.loads((tmp / "document.json").read_text()),
    "chunk_response": json.loads((tmp / "chunk.json").read_text()),
    "rag_sse": (tmp / "rag.sse").read_text(),
}, ensure_ascii=False))
PY
