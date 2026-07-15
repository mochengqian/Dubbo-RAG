#!/usr/bin/env bash
set -euo pipefail

LLAMA_SERVER="${LLAMA_SERVER:-/opt/homebrew/opt/ollama/libexec/lib/ollama/llama-server}"
RERANK_BLOB_SHA256="${RERANK_BLOB_SHA256:-22c9979ce4fbcdc5acdc310c6641c32797eff1aa980b8f7a2db8a8ea23429a48}"
OLLAMA_MODELS="${OLLAMA_MODELS:-${HOME}/.ollama/models}"
MODEL_PATH="${OLLAMA_MODELS}/blobs/sha256-${RERANK_BLOB_SHA256}"

if [[ ! -x "${LLAMA_SERVER}" ]]; then
  echo "llama-server is not executable: ${LLAMA_SERVER}" >&2
  exit 1
fi
if [[ ! -f "${MODEL_PATH}" ]]; then
  echo "reranker blob is missing: ${MODEL_PATH}" >&2
  echo "Run: ollama pull AuditAid/Qwen3_Reranker:0.6B_Q8" >&2
  exit 1
fi

exec "${LLAMA_SERVER}" \
  --model "${MODEL_PATH}" \
  --host "${RERANK_HOST:-127.0.0.1}" \
  --port "${RERANK_PORT:-11435}" \
  --reranking \
  --ctx-size 2048 \
  --batch-size 2048 \
  --ubatch-size 2048 \
  --parallel 1 \
  --threads "${RERANK_THREADS:-8}"
