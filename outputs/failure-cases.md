# Failure cases

These cases are selected from immutable raw runs. Automatic judge findings are pending user review; unresolved cases are intentionally retained.

## failure-01 — field_filter_too_strict

- Question: While tracing `the reported failure` in apache/dubbo-go-pixiu issue #976, what failure evidence is recorded and what is the item's state?
- Scheme / sample: `C` / `dubbo-eval-fault-008`
- Golden rank: `1`
- Error type: `field_filter_too_strict`
- Root cause: Exact repository/Issue filtering was applied only after global Top-50 truncation, so the exact record was absent from the filtered pool.
- Fixed: `true`; commit: `fdfe8ee`
- Side effect: Field-first retrieval scans all 4,668 scored chunks and exact Issue queries can return fewer than Top-10 candidates.
- Current limitation: The fix changes candidate ordering but does not prove all metadata filters are optimal.
- Raw result: `experiments/runs/test-C-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-go-pixiu/issues/976

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-8f44542a23a4dc632cd433d0",
    "raw_id": "github:apache/dubbo-go-pixiu:issue:976",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "issue",
    "number": 976,
    "version": [],
    "url": "https://github.com/apache/dubbo-go-pixiu/issues/976",
    "vector_score": 3.720124351978302,
    "keyword_score": 10.95301513671875,
    "rrf_score": 0.03278688524590164,
    "rerank_score": null
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-2fa3166794893fdd2a0a3d42",
    "raw_id": "github:apache/dubbo-go-pixiu:issue:976",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "issue",
    "number": 976,
    "version": [],
    "url": "https://github.com/apache/dubbo-go-pixiu/issues/976",
    "vector_score": 3.5179583013057707,
    "keyword_score": 10.502229022979737,
    "rrf_score": 0.03225806451612903,
    "rerank_score": null
  }
]
```

Model answer:

```text
The failure evidence recorded is that the JWT validation in pixiu-admin allows a hardcoded default key and does not restrict signing methods [dubbo-8f44542a23a4dc632cd433d0]. The item's state is open [dubbo-8f44542a23a4dc632cd433d0].
```

Before / after fix:

```json
{
  "before": {
    "sample_id": "dubbo-eval-fault-008",
    "question": "While tracing `the reported failure` in apache/dubbo-go-pixiu issue #976, what failure evidence is recorded and what is the item's state?",
    "question_type": "fault_localization",
    "retrieved_top3": [],
    "answer": "INSUFFICIENT_EVIDENCE",
    "golden_document_ids": [
      "github:apache/dubbo-go-pixiu:issue:976"
    ],
    "golden_urls": [
      "https://github.com/apache/dubbo-go-pixiu/issues/976"
    ],
    "golden_points": [
      "Tracked item: issue #976 in apache/dubbo-go-pixiu.",
      "Recorded state: open.",
      "Evidence excerpt: ### ✅ Verification Checklist - [x] 🔍 I have searched the existing issues and confirmed this is not a duplicate ### 🚀 Go Version go1.26.3 ### 📦 Dubbo-go-pixiu Version develop branch ### 🖥️ Server Configuration _No respons"
    ],
    "golden_rank": null,
    "refusal_reason": null
  },
  "after": {
    "sample_id": "dubbo-eval-fault-008",
    "question": "While tracing `the reported failure` in apache/dubbo-go-pixiu issue #976, what failure evidence is recorded and what is the item's state?",
    "question_type": "fault_localization",
    "retrieved_top3": [
      {
        "rank": 1,
        "chunk_id": "dubbo-8f44542a23a4dc632cd433d0",
        "raw_id": "github:apache/dubbo-go-pixiu:issue:976",
        "repository": "apache/dubbo-go-pixiu",
        "source_type": "issue",
        "number": 976,
        "version": [],
        "url": "https://github.com/apache/dubbo-go-pixiu/issues/976",
        "vector_score": 3.720124351978302,
        "keyword_score": 10.95301513671875,
        "rrf_score": 0.03278688524590164,
        "rerank_score": null
      },
      {
        "rank": 2,
        "chunk_id": "dubbo-2fa3166794893fdd2a0a3d42",
        "raw_id": "github:apache/dubbo-go-pixiu:issue:976",
        "repository": "apache/dubbo-go-pixiu",
        "source_type": "issue",
        "number": 976,
        "version": [],
        "url": "https://github.com/apache/dubbo-go-pixiu/issues/976",
        "vector_score": 3.5179583013057707,
        "keyword_score": 10.502229022979737,
        "rrf_score": 0.03225806451612903,
        "rerank_score": null
      }
    ],
    "answer": "The failure evidence recorded is that the JWT validation in pixiu-admin allows a hardcoded default key and does not restrict signing methods [dubbo-8f44542a23a4dc632cd433d0]. The item's state is open [dubbo-8f44542a23a4dc632cd433d0].",
    "golden_document_ids": [
      "github:apache/dubbo-go-pixiu:issue:976"
    ],
    "golden_urls": [
      "https://github.com/apache/dubbo-go-pixiu/issues/976"
    ],
    "golden_points": [
      "Tracked item: issue #976 in apache/dubbo-go-pixiu.",
      "Recorded state: open.",
      "Evidence excerpt: ### ✅ Verification Checklist - [x] 🔍 I have searched the existing issues and confirmed this is not a duplicate ### 🚀 Go Version go1.26.3 ### 📦 Dubbo-go-pixiu Version develop branch ### 🖥️ Server Configuration _No respons"
    ],
    "golden_rank": 1,
    "refusal_reason": null
  }
}
```

## failure-02 — data_missing

- Question: What fix status is recorded for apache/dubbo-go-pixiu issue #900002?
- Scheme / sample: `E` / `dubbo-eval-none-002`
- Golden rank: `None`
- Error type: `data_missing`
- Root cause: The deliberately nonexistent Issue has no frozen corpus record, so retrieval returns no evidence.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Correct behavior for this test; the public corpus window is intentionally truncated and cannot cover all historical items.
- Raw result: `experiments/runs/test-E-r1/results.jsonl`
- Correct public evidence: (no answer expected)

Retrieved Top-3:

```json
[]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-03 — keyword_miss

- Question: According to the frozen apache/dubbo-website material, how is `dubbo.protocols.dubbo.name` represented or used?
- Scheme / sample: `B` / `dubbo-eval-cfg-010`
- Golden rank: `None`
- Error type: `keyword_miss`
- Root cause: BM25 terms favored lexically similar chunks but did not retrieve the frozen golden document in Top-10.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Keyword tokenization uses English identifiers plus CJK characters/bigrams and has no learned synonym expansion.
- Raw result: `experiments/runs/test-B-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-f670065b1e54cbc4221397b5",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/faq/5/38.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/faq/5/38.md",
    "vector_score": null,
    "keyword_score": 14.491673469543457,
    "rrf_score": null,
    "rerank_score": null
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-00e39a83aea700c4ac36e072",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "0.0",
      "0.1",
      "1.0",
      "1.0.8",
      "1.0.9",
      "10.20.160.198",
      "127.0.0.1",
      "2.0.0",
      "2.0.5",
      "2.0.6",
      "2.1.0",
      "2.7.0",
      "2.7.7",
      "3.1.0",
      "3.1.1",
      "3.2",
      "30.123.45.187"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "vector_score": null,
    "keyword_score": 14.207962036132812,
    "rrf_score": null,
    "rerank_score": null
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-9f94592d38d4cfc095a8a2a1",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "0.0",
      "0.1",
      "1.0",
      "10.20.160.198",
      "127.0.0.1",
      "2.7.0",
      "3.1.0",
      "3.1.1",
      "3.2",
      "30.123.45.187"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "vector_score": null,
    "keyword_score": 14.163139343261719,
    "rrf_score": null,
    "rerank_score": null
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-04 — vector_misrecall

- Question: According to the frozen apache/dubbo-website material, how is `dubbo.application.qos-enable` represented or used?
- Scheme / sample: `A` / `dubbo-eval-cfg-004`
- Golden rank: `None`
- Error type: `vector_misrecall`
- Root cause: Vector-only semantic similarity ranked non-golden material above the frozen source.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: The benchmark has one bounded golden source; other relevant chunks are treated as non-golden by strict metrics.
- Raw result: `experiments/runs/test-A-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-4afb21c92cc2a9710c177dc5",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/faq/7/2.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/faq/7/2.md",
    "vector_score": 0.6745611429214478,
    "keyword_score": null,
    "rrf_score": null,
    "rerank_score": null
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-111344fc0ec4fcb013648c6c",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "0.0",
      "0.1",
      "1.0",
      "1.0.8",
      "1.0.9",
      "10.20.160.198",
      "127.0.0.1",
      "2.0.0",
      "2.0.5",
      "2.0.6",
      "2.1.0",
      "2.7.0",
      "2.7.7",
      "3.1.0",
      "3.1.1",
      "3.2",
      "30.123.45.187"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "vector_score": 0.6634721159934998,
    "keyword_score": null,
    "rrf_score": null,
    "rerank_score": null
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-b39591326ae516ccfef3d7c8",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "0.0",
      "0.1",
      "1.0",
      "10.20.160.198",
      "127.0.0.1",
      "2.7.0",
      "3.1.0",
      "3.1.1",
      "3.2",
      "30.123.45.187"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/properties.md",
    "vector_score": 0.6634721159934998,
    "keyword_score": null,
    "rrf_score": null,
    "rerank_score": null
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-05 — rerank_error

- Question: Using only the frozen READMEs, what role does apache/dubbo-go-pixiu describe for itself, and how does that differ from apache/dubbo-go?
- Scheme / sample: `D` / `dubbo-eval-cross-004`
- Golden rank: `5`
- Error type: `rerank_error`
- Root cause: The reranker moved the frozen golden document lower than its hybrid RRF rank.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Reranker scores are model judgments over truncated chunks; no scheme-specific reranker tuning was allowed.
- Raw result: `experiments/runs/test-D-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README.md, https://github.com/apache/dubbo-go/blob/b87881aa2982cdef7b8e7a74a78b3b9682c5af48/README.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-a6ad3e5219bd09dc278f8221",
    "raw_id": "git:apache/dubbo-go-pixiu:08c072042220cf33f6b9af2d74a5f8c49a430971:README_CN.md",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "readme",
    "number": null,
    "version": [
      "2.0",
      "2.0-green.svg"
    ],
    "url": "https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README_CN.md",
    "vector_score": 1.07422034740448,
    "keyword_score": null,
    "rrf_score": 0.014492753623188406,
    "rerank_score": 0.9987597465515137
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-96457109bfe09bb5527d50a6",
    "raw_id": "git:apache/dubbo-go-pixiu:08c072042220cf33f6b9af2d74a5f8c49a430971:README_CN.md",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "readme",
    "number": null,
    "version": [
      "2.0",
      "2.0-green.svg"
    ],
    "url": "https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README_CN.md",
    "vector_score": 1.081985878944397,
    "keyword_score": null,
    "rrf_score": 0.015384615384615385,
    "rerank_score": 0.9985853433609009
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-4e9cf1bfda4e72fb86c2e61f",
    "raw_id": "github:apache/dubbo-go-pixiu:issue:834",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "issue",
    "number": 834,
    "version": [],
    "url": "https://github.com/apache/dubbo-go-pixiu/issues/834",
    "vector_score": 1.1049463033676148,
    "keyword_score": null,
    "rrf_score": 0.016129032258064516,
    "rerank_score": 0.9980816841125488
  }
]
```

Model answer:

```text
Apache/dubbo-go-pixiu describes itself as "a next-generation high-performance AI / API gateway" [dubbo-96457109bfe09bb5527d50a6]. This differs from Apache/dubbo-go, as Apache/dubbo-go-pixiu focuses on AI and API gateway functionality with support for multiple protocols (HTTP, gRPC, Dubbo2, Triple), a plugin and filter framework, and seamless integration with Dubbo services via a sidecar solution for non-Java applications [dubbo-a6ad3e5219bd09dc278f8221]. In contrast, the provided evidence does not specify the role of Apache/dubbo-go, thus the difference cannot be fully established from the given information. INSUFFICIENT_EVIDENCE
```

## failure-06 — citation_not_supported

- Question: According to the frozen apache/dubbo-website material, how is `dubbo.application.qos-enable` represented or used?
- Scheme / sample: `E` / `dubbo-eval-cfg-004`
- Golden rank: `1`
- Error type: `citation_not_supported`
- Root cause: The generated answer lacked a citation or emitted a chunk ID outside the supplied allow-list; post-validation converted it to refusal.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Post-validation prevents unsupported output but increases false refusals when the generator omits an otherwise available citation.
- Raw result: `experiments/runs/test-E-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-096400e36d4d7b272c3b5d9a",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.2.2",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.3669991970062254,
    "keyword_score": 14.623732376098634,
    "rrf_score": 0.030621785881252923,
    "rerank_score": 0.9992161989212036
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-3592da61d19a868b272b9925",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.417544412612915,
    "keyword_score": null,
    "rrf_score": 0.01639344262295082,
    "rerank_score": 0.9982312321662903
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-d1b96ee9b0138c96d3c06d66",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.4125816106796263,
    "keyword_score": null,
    "rrf_score": 0.016129032258064516,
    "rerank_score": 0.9347445964813232
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-07 — generation_factual_error

- Question: According to the frozen apache/dubbo-website material, how is `dubbo.protocol.port` represented or used?
- Scheme / sample: `D` / `dubbo-eval-cfg-009`
- Golden rank: `4`
- Error type: `generation_factual_error`
- Root cause: The fallback qwen3:4b-instruct judge marked a factual error against frozen golden points and supplied evidence.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: The fallback judge is the same model used for answers under a different prompt; its finding is pending user review and must not be described as independent or human adjudication.
- Raw result: `experiments/runs/test-D-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-7d5e92b0c0a6c5084960cb6e",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.4012387871742247,
    "keyword_score": null,
    "rrf_score": 0.014925373134328358,
    "rerank_score": 0.9996428489685059
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-d1b96ee9b0138c96d3c06d66",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.4255953311920164,
    "keyword_score": null,
    "rrf_score": 0.015873015873015872,
    "rerank_score": 0.99959796667099
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-0a95b42e8e39ec3b43ad0f5a",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.3911204814910887,
    "keyword_score": null,
    "rrf_score": 0.014285714285714285,
    "rerank_score": 0.9995748400688171
  }
]
```

Model answer:

```text
The `dubbo.protocol.port` is used to configure the port for the Dubbo protocol, and in the provided evidence, it is set to `12345` in a configuration example [dubbo-d1b96ee9b0138c96d3c06d66]. This configuration is part of the Dubbo protocol settings in an application.properties file [dubbo-d1b96ee9b0138c96d3c06d66].
```

## failure-08 — generation_false_refusal_without_gate

- Question: According to the frozen apache/dubbo-website material, how is `dubbo.application.qos-enable` represented or used?
- Scheme / sample: `D` / `dubbo-eval-cfg-004`
- Golden rank: `1`
- Error type: `generation_false_refusal_without_gate`
- Root cause: The generator refused an answerable case even though scheme D has no deterministic evidence gate.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: This separates model-level refusal from E's gate-induced refusals; prompt behavior is held constant across schemes.
- Raw result: `experiments/runs/test-D-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-096400e36d4d7b272c3b5d9a",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.2.2",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.3669991970062254,
    "keyword_score": 14.623732376098634,
    "rrf_score": 0.030621785881252923,
    "rerank_score": 0.9992161989212036
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-3592da61d19a868b272b9925",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.417544412612915,
    "keyword_score": null,
    "rrf_score": 0.01639344262295082,
    "rerank_score": 0.9982312321662903
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-d1b96ee9b0138c96d3c06d66",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "1.0.0",
      "1.1",
      "1.2",
      "1.3",
      "1.4",
      "1.5",
      "1.6",
      "1.7",
      "10.20.153.10",
      "127.0.0.1",
      "2.0.0",
      "2.1",
      "224.5.6.7",
      "3.1",
      "3.2",
      "3.2.1",
      "3.3",
      "3.3.1",
      "3.3.2",
      "6.5.2"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/config/principle.md",
    "vector_score": 2.4125816106796263,
    "keyword_score": null,
    "rrf_score": 0.016129032258064516,
    "rerank_score": 0.9347445964813232
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-09 — version_conflict_or_miss

- Question: Where should Dubbo 3.1.4 or 3.2.0-beta.3 and earlier users look up the former meaning of Javassist error code 3-3?
- Scheme / sample: `E` / `dubbo-eval-ver-004`
- Golden rank: `1`
- Error type: `version_conflict_or_miss`
- Root cause: Version normalization/filtering or downstream evidence validation did not yield a supported final answer.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Version statements are limited to ten curated frozen source-bound candidates; broader compatibility claims remain out of scope.
- Raw result: `experiments/runs/test-E-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/3/3.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-43b364dbdce7c7dcdeed87a0",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/3/3.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "3.1.4",
      "3.2.0-beta.3"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/3/3.md",
    "vector_score": 2.3052348494529724,
    "keyword_score": 34.020965576171875,
    "rrf_score": 0.0315136476426799,
    "rerank_score": 0.9998729228973389
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-02ec2d080786f0f6faf5a9d2",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/en/overview/mannual/java-sdk/reference-manual/faq/3/3.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "3.1.4",
      "3.2.0-beta.3"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/en/overview/mannual/java-sdk/reference-manual/faq/3/3.md",
    "vector_score": 2.3206613659858704,
    "keyword_score": 69.45484924316406,
    "rrf_score": 0.03278688524590164,
    "rerank_score": 0.9997759461402893
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-848b56d01f91c8f951c3516c",
    "raw_id": "git:apache/dubbo-website:1f46aa33e570bb29b74ca11e38a7b09b7600c984:content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/1/36.md",
    "repository": "apache/dubbo-website",
    "source_type": "documentation",
    "number": null,
    "version": [
      "3.1.4",
      "3.2.0-beta.3"
    ],
    "url": "https://github.com/apache/dubbo-website/blob/1f46aa33e570bb29b74ca11e38a7b09b7600c984/content/zh-cn/overview/mannual/java-sdk/reference-manual/faq/1/36.md",
    "vector_score": 2.149474322795868,
    "keyword_score": 14.675958633422852,
    "rrf_score": 0.025488400488400488,
    "rerank_score": 0.9997658133506775
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

## failure-10 — cross_repository_conflict_or_miss

- Question: Using only the frozen READMEs, what role does apache/dubbo-go-pixiu describe for itself, and how does that differ from apache/dubbo-go?
- Scheme / sample: `E` / `dubbo-eval-cross-004`
- Golden rank: `5`
- Error type: `cross_repository_conflict_or_miss`
- Root cause: Cross-repository filtering/retrieval did not produce a complete supported relationship answer.
- Fixed: `false`; commit: `none`
- Side effect: Not measured
- Current limitation: Repository field constraints prevent number collisions but can reduce recall when relationship evidence is distributed across repositories.
- Raw result: `experiments/runs/test-E-r1/results.jsonl`
- Correct public evidence: https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README.md, https://github.com/apache/dubbo-go/blob/b87881aa2982cdef7b8e7a74a78b3b9682c5af48/README.md

Retrieved Top-3:

```json
[
  {
    "rank": 1,
    "chunk_id": "dubbo-a6ad3e5219bd09dc278f8221",
    "raw_id": "git:apache/dubbo-go-pixiu:08c072042220cf33f6b9af2d74a5f8c49a430971:README_CN.md",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "readme",
    "number": null,
    "version": [
      "2.0",
      "2.0-green.svg"
    ],
    "url": "https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README_CN.md",
    "vector_score": 1.07422034740448,
    "keyword_score": null,
    "rrf_score": 0.014492753623188406,
    "rerank_score": 0.9987597465515137
  },
  {
    "rank": 2,
    "chunk_id": "dubbo-96457109bfe09bb5527d50a6",
    "raw_id": "git:apache/dubbo-go-pixiu:08c072042220cf33f6b9af2d74a5f8c49a430971:README_CN.md",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "readme",
    "number": null,
    "version": [
      "2.0",
      "2.0-green.svg"
    ],
    "url": "https://github.com/apache/dubbo-go-pixiu/blob/08c072042220cf33f6b9af2d74a5f8c49a430971/README_CN.md",
    "vector_score": 1.081985878944397,
    "keyword_score": null,
    "rrf_score": 0.015384615384615385,
    "rerank_score": 0.9985853433609009
  },
  {
    "rank": 3,
    "chunk_id": "dubbo-4e9cf1bfda4e72fb86c2e61f",
    "raw_id": "github:apache/dubbo-go-pixiu:issue:834",
    "repository": "apache/dubbo-go-pixiu",
    "source_type": "issue",
    "number": 834,
    "version": [],
    "url": "https://github.com/apache/dubbo-go-pixiu/issues/834",
    "vector_score": 1.1049463033676148,
    "keyword_score": null,
    "rrf_score": 0.016129032258064516,
    "rerank_score": 0.9980816841125488
  }
]
```

Model answer:

```text
INSUFFICIENT_EVIDENCE
```

