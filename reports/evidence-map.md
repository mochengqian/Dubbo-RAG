# Evidence map

`user_confirmed` remains false for candidate evaluation and automatic judge review. A claim marked “conditional” may be used only with that qualification.

| Candidate claim | Upstream baseline | Custom code / commit | Test or validation | Data / run evidence | User confirmed | Resume status |
|---|---|---|---|---|---|---|
| Audited upstream main chain and separated inherited capabilities | `2c9c473…` | `docs/audit/*`, `6234d69` | `evidence/code-capabilities.json` | repository/runtime audit logs | n/a | allowed |
| Built reproducible local runtime and completed real RAG request | `2c9c473…` | local profile/runtime scripts, `fb696ce` | Java tests + SSE smoke | `evidence/runtime/*` | n/a | allowed as local smoke |
| Built Dubbo corpus pipeline | `2c9c473…` | `scripts/dubbo/collect|clean|chunk`, `4136c20` | invariants and rerun hashes | 1,048 raw / 1,047 clean / 4,668 chunks | n/a | allowed |
| Added Dubbo metadata and query parser | `2c9c473…` | parser/model/storage changes, `74a89a2` | focused Java tests | metadata import manifest | n/a | allowed |
| Adapted inherited hybrid retrieval to Dubbo fields | `2c9c473…` | field adapter, `c4fa21c`; experiment fix `fdfe8ee` | Java/Python tests and before/after smoke | `smoke-C-r1`, `smoke-C-r2` | n/a | allowed; do not claim hybrid framework from scratch |
| Added structured citations and evidence gate | `2c9c473…` | `4b28227` | 31 Java tests + real SSE allow/refuse smoke | SSE traces and E raw runs | n/a | allowed |
| Froze AI-built, cross-verified candidate evaluation set | `2c9c473…` | `6d5013e` | `validate_frozen.py` | 103 total, 31 tune, 72 test | no | conditional; never call human evaluation |
| Ran A–E three times on fixed test | `2c9c473…` | runner `8c075d6`, fix `fdfe8ee` | `validate_runs.py` | 15 runs / 1,080 rows, evidence commit `703f530044af027c6dbdbd859febe59af8350a68` | no | allowed with exact protocol |
| Reported answer-quality scores | `2c9c473…` | judge/report scripts, evidence commit `703f530044af027c6dbdbd859febe59af8350a68` | judge schema + review checklist | 360 raw fallback judgments mapped to 1,080 rows; distinct judge failure retained | no | conditional: label automatic same-model judge |
| Enterprise/production/high-concurrency outcome | none | none | none | none | no | prohibited |
