# 0004 — Dubbo evaluation protocol

Status: accepted for the frozen candidate set; user review is still pending.

## Decision

The evaluation set is generated only from the frozen corpus, then checked by a separate program that reopens the raw records. System answers and retrieval rankings are never inputs to question generation, golden points, acceptance, or the tune/test split.

The canonical experiment input is `datasets/evaluation/v3/frozen/all.jsonl`. It contains 103 AI-authored and independently cross-verified candidates: 31 tune rows and 72 test rows. The fixed split is produced by SHA-256 ordering over IDs at 30/70. The six rejected v3 candidates remain in `datasets/evaluation/v3/candidate/verified-candidates.jsonl` with `disputed` reasons and are not silently deleted.

This data must be described as an “AI-built and independently cross-verified candidate evaluation set,” not as a human evaluation set. `user_confirmed` remains `false` until the owner completes the generated checklist.

## Verification rules

For an answerable candidate, the verifier requires all of the following:

- every raw ID exists in the frozen raw JSONL and in the processed corpus;
- repository, source type, number, state, release tag and public URL match across candidate, raw and processed records;
- the evidence excerpt occurs in the reopened raw body after applying the same secret-redaction and Markdown normalization rules;
- every golden chunk exists and points back to a golden raw ID;
- configured required evidence terms occur in reopened source text;
- the question does not copy a sufficiently long source title verbatim.

For a refusal candidate, the verifier requires empty golden document/chunk/URL lists and searches every raw record for declared absence terms. A collision is marked `disputed`, even if it may be only a common-word collision.

## Split and freeze rules

- Candidate IDs and questions are unique.
- Accepted rows are ordered by `SHA-256("dubbo-rag-eval-v1:" + id)`.
- The first rounded 30% become tune; the remainder become test.
- Frozen files include both split-specific JSONL and the union.
- All hard and all refusal rows, plus a stable sample of at least 20% of the remaining rows, enter `review-checklist.csv`.
- The manifest records SHA-256 and byte size for candidates, raw corpus, processed corpus, chunks, frozen files, statistics and checklist.
- Rerunning with the same `frozen_at` must reproduce every byte. The v3 aggregate hash matched before and after the verification rerun.
- After this freeze, experiments may tune only against `tune.jsonl`; they must not change questions, golden points, evidence IDs or test rows.

## Rejected iterations retained as evidence

The first mechanically valid freeze was not used because semantic sampling showed dependency changelog PRs being treated as failures and values such as license `2.0` being treated as Dubbo compatibility evidence. Those bytes and hashes remain under `datasets/evaluation/archive/v1/`.

The second iteration introduced semantic source selection but its verifier removed entire fenced code blocks, incorrectly rejecting configuration evidence stored in YAML/properties examples. Its frozen artifacts remain under `datasets/evaluation/v2/`.

The third iteration preserves fenced code content, restricts failure questions to real Issues with title-level failure signals, and uses ten curated source-bound Dubbo version statements. It is the only dataset permitted for A–E experiments.

## Consequences and limitations

Cross-verification proves provenance and deterministic linkage, not human correctness. The checklist therefore remains a required owner task. Golden points often contain bounded excerpts rather than exhaustive prose answers, so answer grading must use the manual rubric and preserve raw judge output. No result from tune may be reported as a fixed-test result.

## Controlled experiment runtime

All A–E schemes use the same frozen test SHA-256 `8ebccd2ad67e310eee9a58763b6ffa95ac4c7e63e70c303c24683f7930d1f1b7`, corpus chunk SHA-256 `4af9251a09977753d9ce4d19dc49307a1938afa5a1ad628decb07ffbbb144ecf`, answer model, embedding model, reranker, prompt, Top-K, candidate limits, truncation limits, concurrency and timeout. `scripts/dubbo/evaluate/validate_experiment_configs.py` enforces these controls before experiments.

The full index has shape 4,668 × 1,024 and SHA-256 `d974cbc345f73308389a1e253e138abac418f1cd0e385a99a9dcdab44449f37b`. Its build manifest records 1,097,849 embedding usage tokens and 589,440.074 ms elapsed time. Those figures describe this one index build and are not query-performance claims.

Answer and embedding requests are isolated into Ollama processes on ports 11436 and 11434 respectively. An observed development run showed alternating models in one process incurred a 3.70-second model load, so process isolation removes that avoidable setup artifact while leaving models and per-scheme controls identical. Reranking runs in llama.cpp on port 11435 with physical batch 2,048; the initial 512-token batch rejected a 540-token input and its failed run is retained.
