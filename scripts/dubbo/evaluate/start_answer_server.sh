#!/usr/bin/env bash
set -euo pipefail

# Keep the answer model in a process separate from the embedding server so
# alternating requests do not evict one another during controlled experiments.
export OLLAMA_HOST="${OLLAMA_ANSWER_HOST:-127.0.0.1:11436}"
export OLLAMA_MAX_LOADED_MODELS="${OLLAMA_MAX_LOADED_MODELS:-1}"
export OLLAMA_NUM_PARALLEL="${OLLAMA_NUM_PARALLEL:-1}"
export OLLAMA_KEEP_ALIVE="${OLLAMA_KEEP_ALIVE:-24h}"
exec ollama serve
