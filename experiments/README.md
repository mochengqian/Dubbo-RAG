# Reproducible A–E experiments

These experiments use the frozen 72-row test split and the full 4,668-chunk corpus index. Development runs whose IDs start with `dev-` are retained as debugging evidence and are not reportable benchmark runs.

## Exact local models

- Answer: Ollama `qwen3:4b-instruct`, artifact `0edcdef34593`, native chat endpoint `http://127.0.0.1:11436/api/chat`, temperature 0, seed 42, max 180 output tokens, context 8192.
- Embedding: Ollama `qwen3-embedding:0.6b`, artifact `ac6da0dfba84`, OpenAI-compatible endpoint `http://127.0.0.1:11434/v1/embeddings`, 1024 dimensions.
- Rerank: `AuditAid/Qwen3_Reranker:0.6B_Q8`, GGUF blob SHA-256 `22c9979ce4fbcdc5acdc310c6641c32797eff1aa980b8f7a2db8a8ea23429a48`, served by Ollama 0.32.0's bundled llama.cpp server at `http://127.0.0.1:11435/v1/rerank`.

The answer and embedding models run in separate Ollama server processes to prevent model eviction between alternating requests. This is a runtime isolation choice, not a model change. Every A–E config uses identical model IDs, prompt, limits, timeouts and concurrency.

## Start and validate

Run the ordinary Ollama service on port 11434 for embeddings. In two additional terminals:

```bash
bash scripts/dubbo/evidence/run_logged.sh scripts/dubbo/evaluate/start_answer_server.sh
bash scripts/dubbo/evidence/run_logged.sh scripts/dubbo/evaluate/start_reranker_server.sh
```

Then validate controls and execute an immutable run:

```bash
bash scripts/dubbo/evidence/run_logged.sh work/experiment-venv/bin/python scripts/dubbo/evaluate/validate_experiment_configs.py
bash scripts/dubbo/evidence/run_logged.sh work/experiment-venv/bin/python scripts/dubbo/evaluate/run_experiment.py --config experiments/configs/A-vector.json --run-id smoke-A-r1 --limit 10
```

The runner refuses to overwrite an existing run directory. Each result row preserves the frozen sample, full Top-10 chunks and metadata, channel/rerank scores, evidence decision, answer, citations, token counts, raw final model event and stage latency. The manifest hashes config, corpus, evaluation file, vector index, prompt and raw results.

The first `smoke-C/D/E-r1` runs exposed a candidate-ordering defect: applying exact repository/Issue filters only after global Top-50 truncation produced empty retrieval for four answerable smoke questions. Those runs are retained. The runner now applies field filters and boosts across the full scored corpus before each channel is truncated; `dev-C-fieldfix-001` confirms all four exact records return at rank 1, while the deliberately absent Issue remains empty.

## Rejected reranker paths

`sam860/qwen3-reranker:0.6b-Q8_0` produced effectively constant scores through both Ollama chat and llama.cpp rerank probes, so it is retained only as failed evidence and is not used. A Hugging Face download/API attempt timed out. The selected AuditAid GGUF returned ordered relevance scores in a three-document functional probe; that single probe is not a benchmark metric.
