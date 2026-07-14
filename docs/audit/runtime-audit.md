# Runtime audit (initial)

Collected at 2026-07-14 on the local machine. Raw output is `evidence/environment/environment-audit.txt`.

| Item | Observed fact | Impact |
|---|---|---|
| OS | macOS 26.5.1, arm64 | Docker images and native tools must support arm64 |
| CPU/GPU | Apple M5, 10 CPU cores, 8 GPU cores | local CPU/Metal possible; no CUDA |
| Memory | 16 GiB | avoid enabling all middleware and large local models at once |
| Disk | 276 GiB available | sufficient for bounded corpus and containers |
| Java | Maven sees Homebrew OpenJDK 25.0.2; system `java` shim is unregistered | project targets Java 17; set explicit `JAVA_HOME` and verify build compatibility |
| Maven | 3.9.14 | available |
| Docker | CLI 29.3.1, Compose 5.1.1; daemon not running | container runtime currently blocked until Docker Desktop/daemon starts |
| Node/npm | 25.8.1 / 11.16.0 | available, but newer than typical frontend support range |
| Python | 3.9.6 | available for corpus/evaluation scripts |
| Ollama | not installed | no local model endpoint now |
| Model credentials | no common provider environment-variable names detected | remote model calls currently blocked; no secret values were read or logged |
| GitHub network | API reachable; anonymous core quota 60/60 at audit | bounded unauthenticated collection is possible; full issue/PR collection needs careful caching/windowing |
| GitHub web | direct homepage probe timed out once | Git/API clone still succeeded; preserve network failures |

Default application dependencies are PostgreSQL/pgvector, Redis, S3-compatible object storage, RocketMQ, optional Elasticsearch, and optional MCP server. The minimal runtime will start with PostgreSQL + Redis + PG vector and will explicitly disable or replace nonessential startup dependencies only after verifying conditional beans. A successful Maven build, backend start, real API request, knowledge write/import and RAG query remain phase-2 acceptance criteria, not audit claims.
