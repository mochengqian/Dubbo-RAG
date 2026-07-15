# Experiment report

## Scope and reproducibility

- Frozen upstream: `2c9c4734f3d452f754eb8121cff688baa578cbef`.
- Frozen test: 72 rows (`8ebccd2ad67e310eee9a58763b6ffa95ac4c7e63e70c303c24683f7930d1f1b7`), of which 61 are answerable and 11 permit refusal.
- Corpus: 4,668 chunks (`4af9251a09977753d9ce4d19dc49307a1938afa5a1ad628decb07ffbbb144ecf`).
- A–E: three complete runs each, 15 runs and 1,080 raw result rows; `experiments/summaries/run-validation.json` reports zero structural errors.
- Answer model: Ollama `qwen3:4b-instruct` artifact `0edcdef34593`; embedding: `qwen3-embedding:0.6b` artifact `ac6da0dfba84`; reranker: `AuditAid/Qwen3_Reranker:0.6B_Q8` blob `22c9979…`. The attempted distinct `qwen3:4b` judge was unreliable; final automatic scoring falls back to the same `qwen3:4b-instruct` model with a grading prompt.
- Local billed API cost is USD 0. Electricity is not estimated. The automatic judge checklist remains pending user review.

## A–E definitions

- A: vector only; no rewrite or rerank.
- B: BM25 keyword only.
- C: keyword + vector + Dubbo field adaptation + RRF.
- D: C + Qwen3 rerank.
- E: D + structured citations + deterministic evidence gate/refusal.

## Retrieval effectiveness (three-run mean)

| Scheme | Recall@1 | Recall@3 | MRR | Top3 irrelevant | Correct Issue/PR hit |
|---|---:|---:|---:|---:|---:|
| A | 0.1311 | 0.2623 | 0.2271 | 0.8852 | 0.0000 |
| B | 0.0656 | 0.1311 | 0.1200 | 0.9508 | 0.0000 |
| C | 0.7377 | 0.9016 | 0.8273 | 0.3552 | 0.6111 |
| D | 0.7869 | 0.9016 | 0.8672 | 0.4153 | 0.6111 |
| E | 0.7869 | 0.9016 | 0.8672 | 0.4153 | 0.6111 |

Recall/MRR and Top3 irrelevant ratio exclude the 11 refusal questions. Top3 irrelevant uses a strict `3 × 61` denominator; a missing slot or non-golden document is irrelevant. Correct Issue/PR hit has 18 answerable tracking questions per run.

## Answer, citation and refusal effectiveness (three-run mean)

| Scheme | Faithfulness | Relevance | Strict citation accuracy | Strict citation completeness | Judge citation support | Correct refusal | False refusal | Factual error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0.4306 | 0.4306 | 0.3793 | 0.3333 | 0.4167 | 1.0000 | 0.7049 | 0.5694 |
| B | 0.3472 | 0.3472 | 0.5625 | 0.5000 | 0.3472 | 1.0000 | 0.8361 | 0.6528 |
| C | 0.7222 | 0.6528 | 0.8033 | 0.8269 | 0.6458 | 1.0000 | 0.1475 | 0.3611 |
| D | 0.7569 | 0.7431 | 0.7442 | 0.7679 | 0.7153 | 1.0000 | 0.0820 | 0.2778 |
| E | 0.7847 | 0.7847 | 0.8351 | 0.7907 | 0.7778 | 1.0000 | 0.2951 | 0.2222 |

Faithfulness, relevance, judge citation support and factual error are same-model `qwen3:4b-instruct` automatic judgments, not human ratings. Strict citation accuracy/completeness, refusal rates and retrieval metrics are deterministic rules over frozen evidence. Plausible non-golden evidence is counted as non-golden by the strict citation metrics.

Observed absolute changes (not percentage claims): E Recall@3 minus A Recall@3 = `0.6393`; E strict citation accuracy minus D = `0.0909`. The evidence gate also increased false refusals: E minus D = `0.2131`. Formula: `after - before`, n=72 per run (retrieval denominator 61), three repetitions, same machine and model controls.

## Performance and token observations (three-run mean)

| Scheme | Retrieval avg ms | Retrieval P95 ms | Rerank avg ms | TTFT P50 ms | Record P95 ms | Input tokens/run | Output tokens/run |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 235.7874 | 381.6196 | N/A | 3312.5288 | 11831.7540 | 90789.0000 | 2293.0000 |
| B | 41.6487 | 89.0680 | N/A | 2789.3263 | 6697.1619 | 79270.0000 | 1315.0000 |
| C | 298.4049 | 432.2302 | N/A | 2776.0248 | 12694.1029 | 74625.0000 | 6470.0000 |
| D | 2534.4966 | 4587.0882 | 2329.2660 | 2895.0113 | 16682.2539 | 78896.0000 | 6957.0000 |
| E | 2323.9351 | 4462.0547 | 2097.1318 | 2690.5028 | 15920.0474 | 64624.0000 | 6454.0000 |

Latency is local single-concurrency observation on macOS arm64 (Apple M5, 16 GiB), not a capacity or production benchmark. E can have fewer model calls because deterministic gate refusals skip generation.

Each metric's `mean / min / max / population standard deviation` is stored in `experiments/summaries/metrics.json` and flattened in `metrics.csv`. Key reproducibility rows are:

| Scheme | Recall@1 mean/min/max/std | Record latency average mean/min/max/std |
|---|---|---|
| A | 0.1311 / 0.1311 / 0.1311 / 0.0000 | 5307.0313 / 5136.6412 / 5438.9584 / 126.3816 |
| B | 0.0656 / 0.0656 / 0.0656 / 0.0000 | 3625.6209 / 3183.8721 / 3978.1773 / 330.3500 |
| C | 0.7377 / 0.7377 / 0.7377 / 0.0000 | 7391.4005 / 6761.4216 / 8007.4363 / 508.7789 |
| D | 0.7869 / 0.7869 / 0.7869 / 0.0000 | 10240.7834 / 9345.9531 / 10981.8730 / 676.6514 |
| E | 0.7869 / 0.7869 / 0.7869 / 0.0000 | 9005.6210 / 7728.8394 / 9799.0305 / 911.6502 |

## Raw evidence and limitations

- Raw runs: `experiments/runs/test-[A-E]-r[1-3]/results.jsonl`.
- Failed distinct-judge raw output: `experiments/judging/qwen3-4b-test-v1/results.jsonl` and interrupted `qwen3-4b-test-v1-retry1`. Reportable fallback judge raw output: `experiments/judging/qwen3-4b-instruct-fallback-v2/results.jsonl`.
- Recomputed metrics: `experiments/summaries/metrics.json` and `.csv`.
- Failure analysis: `reports/failure-cases.md` and `experiments/summaries/failure-cases.json`.
- Human review remains pending for `experiments/summaries/judge-review-checklist.csv` and the evaluation dataset checklist.
