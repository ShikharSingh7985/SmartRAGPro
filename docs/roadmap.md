# Six-phase roadmap

## Phase 1 — Foundation and working MVP (delivered baseline)

Implemented: empty-workspace audit, modular API/worker, secure multi-user auth,
digital-PDF upload/ingestion, configurable embeddings, tenant-scoped Qdrant retrieval,
Gemini answer adapter, page citations, persistent conversations, Streamlit, migrations,
Compose, locked dependencies, CI and automated tests. See `docs/validation.md` for
executed results and `docs/setup/local-development.md` for reproducible commands.

Local milestone identifier: `v0.1.0-mvp` on branch `main`, with commit message
`feat: establish SmartRAG Pro MVP`. Resolve the exact baseline with
`git rev-parse v0.1.0-mvp^{commit}`. Both automated modes pass 35 tests; see validation.

GitHub milestone verified on 2026-11-04:

- Repository: https://github.com/ShikharSingh7985/SmartRAGPro
- Remote: `origin`; branch: `main`.
- Baseline commit: `82f41c6098fe14e20ee5a3109665e9edec719890`.
- Annotated tag: `v0.1.0-mvp`, resolving to that baseline commit.
- The supplied repository had no branches/tags. The baseline and tag were pushed
  atomically without force. Direct `git ls-remote` confirmed the branch hash and
  the annotated tag's dereferenced commit against the local baseline.
- This documentation update follows the tagged baseline; the tag remains unchanged.

Local JWT/database/S3 credentials remain in ignored `.env`. The user configured
`GEMINI_API_KEY` locally. A real document embedding call succeeded; Gemini generation
returned HTTP **503** from the provider. No invalid-key, quota or missing-model
indication was found in the sanitized diagnostic. Live generation and a full live
PDF/chat acceptance workflow remain **pending provider availability**, not mocked or
claimed successful. Retry the explicit provider probe when service availability
recovers. All 35 automated tests in each previously executed mode remain recorded
separately from this live check. Phase 2 has not started.

## Phase 2 — Rich document ingestion (implemented)

Implemented after explicit user direction on 2026-11-06: Docling structure, selective
Tesseract OCR, PyMuPDF fallback, table JSON/header context, private figure assets and
previews, quality metadata, configurable modes, token-aware chunks, embedding index
identity/vector reuse, content-hash deduplication, Redis/Dramatiq delivery with SQL
outbox recovery, progress/cancel/retry/reindex, frontend controls, additive migrations
and synthetic representative fixtures. See [actual Phase 2 evidence](phase2-validation.md).

Validation: 49 native tests passed (2 expected OCR skips), 51 real-service tests passed,
real Docling digital/rasterized table probes passed, and all four synthetic document
types reached ready through the real application and Google embedding provider.
The 520-page synthetic extraction benchmark measured 3.625 s / 171.30 MiB sampled RSS;
its scope excludes embeddings, vision and Docling inference.

Git destination remains `origin` / `main` at the supplied SmartRAGPro repository.
Phase 2 commit message: `Improve PDF processing and background ingestion` (plain English,
as requested). The Phase 1 milestone tag is preserved. Resolve the phase commit by
that message in Git history; the completion report records the remote-verified hash.

Optional live Gemini vision and local-embedding acceptance remain unverified; no chart
understanding accuracy is claimed. Live Gemini answer generation's earlier 503 is not
silently considered repaired by successful embedding calls. Core ingestion is ready
for review/Phase 3 planning. Phase 3 requires a new explicit user instruction.

## Phase 3 — Conversational orchestration

Implemented after explicit user direction: deterministic LangGraph orchestration,
PostgreSQL checkpointer/message transactions, finite recent context, incremental
extractive synopses and distant recall, contextual query rewriting, ordered answer
references, strict scoped evidence/citations, multi-document comparisons, conversation
rename/delete/export/scope management and Streamlit recovery controls. Historical source
associations preserve deletion privacy even after scope changes. SSE was considered;
this phase returns complete verified replies with processing indicators.

See [Phase 3 validation and live-service gate](phase3-validation.md),
[architecture](architecture/conversations.md) and [setup/API](setup/conversations.md).
The synthetic overfitting conversation passes across fresh clients, with checkpoint
restore additionally checked in a separate interpreter. Native and real-service
regressions, atomic rollback and cross-user isolation are documented in that evidence.
The live HTTP check ingested its synthetic PDF, then returned 503 on the first chat turn;
real Gemini conversation acceptance remains unverified. Optional Gemini rewriting is
also not claimed live-validated. No production-readiness or unlimited-context claim.

Git milestone uses the existing origin/main and plain English message
`Add persistent document conversations`. Final checks: 63 native tests passed with
3 expected host/service skips; all 66 real-service tests passed. Formatting, lint,
type checks and staged secret/artifact scanning passed. Implementation commit
`6434b2c87175e3ff74324c579daaef8ac12d90bd` was pushed to origin/main and independently
verified with `git ls-remote` on 2026-11-06. The following documentation-only commit
records that verified milestone. Do not start Phase 4 automatically.

## Phase 4 — Retrieval quality, grounding and performance (user-revised scope)

The user explicitly replaced the earlier proposed order with retrieval quality,
grounding, performance and reproducible evaluation. Implemented persistent scoped SQL
BM25, configurable dense/BM25/RRF/rerank modes, bounded query-vector caching, legacy
backfill without reembedding, 108 labeled synthetic questions with fixed splits,
real Google embedding experiments, separate real Gemini answer samples, vectorizer
RSS comparisons, real-service probes and generated reports/charts.

Dense remains default because validation chose zero lexical share. This synthetic
held-out corpus has a dense Recall@5 ceiling; there is no claim of improved real-world
accuracy. See [measured results and limits](benchmarks/retrieval-comparison.md),
[performance](benchmarks/latency-and-memory.md) and [reproduction/review](../evaluation/README.md).
Representative human-reviewed documents and semantic answer review remain outstanding.
Full validation: 69 native tests passed with three expected host/service skips; all
72 real-service tests passed. The final focused PostgreSQL regression also checks
the complete-index fallback and cleanup. Formatting, lint and type checks pass.
Implementation commit `04ed2a6f52728ed9a50ef4dc88486bdc173999eb` was pushed to the
existing origin/main and independently verified with `git ls-remote` on 2026-11-06.
A following documentation-only commit records this verified milestone. Phase 5 had not started at that milestone.

The earlier live Gemini gate is now resolved for the locally selected
`gemini-3.5-flash-lite`: the rebuilt application completed all four live HTTP turns,
fresh-client login/history restoration and expected page citations. Full ingestion
and whole-turn timings are captured in evaluation/results/live_workflow.json.

## Phase 5 - Security hardening (explicit user scope)

Implemented session rotation/reuse revocation, account lifecycle controls, upload and
processing limits, versioned ingestion/retrieval/memory poisoning defenses, private
object-key checks, worker-generated previews, plain-text model rendering, runtime DB
roles and authenticated Redis/Qdrant. Architecture and all security documents live in
[the security report](security/adversarial-test-report.md), with machine-readable
adversarial, dependency, infrastructure and regression evidence under evaluation/security/.

The final native suite passed 129 tests with seven expected skips. The complete
disposable-service suite passed 132 tests; five final focused PostgreSQL/
security regressions and four final account-lifecycle service checks also passed.
Resource creation rechecks the active owner under the same lock as deletion, preventing
in-flight uploads/chats from surviving revocation. The synthetic retrieval regression preserved earlier
metrics. Historical live model failures remain recorded. The existing deployed image
passed seven of eight HTTP acceptance checks but falsely quarantined educational text;
the current v3 source fixes quotation handling and passes the exact PDF regression.
The final application rebuild was declined, so deployment acceptance remains open.
No production-readiness or general prompt-injection immunity is claimed.

Git milestone: implementation commit `429fce00089300f33e43af43a5190fbfe4ca02e5`
was pushed to the existing origin/main and independently verified on 2026-11-06.
Lifecycle follow-up `a1dc307a540434df5afbd3d234666f67e4de6b22` was also pushed to
origin/main and independently verified on 2026-11-06. This following documentation
commit records those verified source milestones; deployment acceptance remains open.
Staged-byte scanning passed for 70 implementation files and ten follow-up files; the
initial complete tracked-source scan passed for 177 files. No secrets or private PDFs
were committed. This milestone preceded explicit Phase 6 authorization. See
[secure setup and final acceptance commands](security/local-hardening.md).

## Phase 6 — Production operations (explicitly authorized)

Implemented content-free OpenTelemetry with durable job trace context, consent-gated
Langfuse export, safe JSON logs/errors, bounded provider and
cleanup recovery, pool limits, worker health, source fingerprints, backup/restore
tooling, expanded container/integration CI, synthetic load and real-provider acceptance.
See the [final architecture review](architecture/final-review.md),
[measured report](benchmarks/final-report.md), [release notes](release/notes.md),
[readiness gate](release/readiness.md) and [deployment guide](deployment/cloud.md).

The complete native and real-service suites pass; final machine-readable counts
and execution times are in evaluation/release/summary.json and the generated report.
Live acceptance passed four contextual turns across an actual API restart, eight
security checks (including the educational-PDF false-positive regression) and
a disposable PostgreSQL checksum/restore canary.
Initial fourth-turn abstentions are preserved; prompt v3 now answers supported parts
and explicitly identifies absent details. Unknown grouped citations cannot persist.
Cached-embedding retrieval regression reproduced every historical quality metric.
All 32 deterministic policy cases passed; installed and optional locked dependency
audits found no known vulnerabilities. These are scoped checks, not security immunity.

The 1/5/10/25-user load experiment uses isolated model/embedding doubles and real
disposable infrastructure; it is not live Gemini scale. Cloud/TLS deployment,
hosted Langfuse delivery, human-reviewed quality, full off-host recovery and alert
notification routing remain pending. No v1.0.0 tag is justified by local checks alone.
Initial operations commit `d24545ebb7737d03982b91fc89ad9800d6cd2b1b` was pushed
to origin/main and independently verified. Both expanded GitHub Actions jobs passed
in run `42339267657`. A subsequent semantic review exposed a stale ordinal list that
the first live citation-only assertion missed. The correction handles prose and
descriptive labels, preserves named variants, clears unrecognized stale lists and
strengthens the live expected-method assertion. Failed runs remain in the evidence.
Correction commit `88f43dec3e5d46b38d957e81e502678d3f6f9d11` was pushed to
the same origin/main and independently verified with `git ls-remote` on 2026-11-07.
Both GitHub Actions jobs passed in run `42342857874`. Its local final gate passed
144 native tests with eight expected skips and all 152 real-service tests. The
strengthened live four-turn test matched the current source fingerprint, selected
early stopping correctly, cited page 3 and identified the missing source example.
This subsequent documentation-only milestone records those verified source results.
No v1.0.0 tag or public deployment is claimed while the remaining gates are open.

Phases 1–6 have received explicit user scopes. Do not begin further work automatically.
The project does not claim public production deployment merely from local validation.

### Optional Langfuse chat content capture

At the user's request, `LANGFUSE_CAPTURE_CONTENT` enables bounded, redacted question,
rewrite, selected-evidence and committed-answer observations for authorized chats.
Default configuration remains metadata-only. Two sequential live Gemini turns on a
public synthetic PDF verified exact input/output readback, rewrite and evidence IO,
and the same session ID in hosted Langfuse. Focused native regression: 49 passed,
one skipped; Ruff and mypy passed. No previous traces were backfilled.

### Browser session restoration

Added a FastAPI browser login bridge, opaque HttpOnly cookie and fixed-expiry Redis
session records with account token-version revocation. The existing bearer-token
API and refresh rotation remain intact. The focused auth, frontend, security and
observability suite passed 83 tests (four skips). Headless Chrome verified sign-in,
reload, second-tab restoration and logout revocation on the real local stack after
correcting the browser login form's Origin and redirect policy.

### Hosted observability migration

The local monitoring stack has been retired at the user's request. Direct, opt-in
Langfuse Cloud export is the sole observability destination. Existing request
correlation, safe logs, job trace propagation and service health checks are retained.
Hosted ingestion and readback passed for a synthetic trace on 2026-12-24.
The live application rerun passed all 24 checks, including five ingestion traces
and five Gemini/citation-verification traces. The initial lookup missed two operations
on large traces; name-filtered observation queries corrected that verification gap.
A four-turn live conversation initially abstained on the final example request.
The updated grounded prompt passed all four turns on retry, including fresh-client
restoration. Both initial and retry results are retained under `evaluation/release/`.
The native suite reported 155 passed, eight skipped and one frontend timeout during
container builds; both frontend tests then passed in isolation. The real-service suite
reported 162 passed, two skipped and three fixture teardown errors; all three malware
protocol cases passed after limiting the socket mock lifetime. The final focused
observability/conversation/workflow run passed 47 tests with one skip. Ruff, formatting,
mypy, container builds and health checks passed. These results have separate scopes.
