# Evaluation artifact map

| Location | Role | May be used for A–E experiments? |
|---|---|---|
| `archive/v1/` | Rejected first freeze, including its original manifest; mechanically linked but semantic sampling exposed dependency/version false positives | No |
| `v2/` | Rejected second freeze; records the verifier bug that discarded fenced code blocks | No |
| `v3/` | Canonical frozen AI-built, independently cross-verified candidate set | Yes |
| `candidate/candidates-v3.jsonl` | Pre-verification v3 candidate pool | No |
| `v3/candidate/verified-candidates.jsonl` | All v3 candidates including disputed rows and reasons | Audit only |
| `v3/frozen/tune.jsonl` | Frozen tuning split | Tuning only |
| `v3/frozen/test.jsonl` | Frozen fixed test split | Yes, fixed-test reporting |
| `v3/frozen/all.jsonl` | Frozen union, useful for integrity checks | Only when a report explicitly says it evaluates the union |
| `v3/frozen/review-checklist.csv` | Pending owner review scope | Human review only |

The canonical manifest is `datasets/manifests/dubbo-evaluation-frozen-v3.json`. The dataset is not a human evaluation set and has not been confirmed by the user.
