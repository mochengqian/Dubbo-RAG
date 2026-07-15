#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT"

python3 scripts/dubbo/collect/collect_git_sources.py
python3 scripts/dubbo/collect/collect_github.py
python3 scripts/dubbo/clean/clean_corpus.py
python3 scripts/dubbo/chunk/chunk_corpus.py
python3 scripts/dubbo/report/corpus_statistics.py
python3 scripts/dubbo/report/validate_corpus.py
python3 scripts/dubbo/report/build_corpus_manifest.py
python3 scripts/dubbo/report/render_corpus_summary.py
python3 scripts/dubbo/report/hash_artifacts.py
