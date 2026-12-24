# Monitoring and tracing

Run `uv run python -m scripts.configure_security`, then:

```powershell
docker compose up -d --build --remove-orphans
```

Langfuse Cloud is the observability destination. The main Compose stack includes
all application services. No local monitoring containers are required.

The API supplies generated `X-Request-ID` values. JSON logs contain timestamp,
severity, service, request/trace ID, operation, safe metadata and error category.
Free-form library messages, formatting arguments, SQL text, tracebacks and exception
strings are deliberately omitted. Debug failures using the operation/category and
correlated stage traces. Do not enable SDK HTTP debugging for private workloads.

Spans cover API requests, SQL timing without statements, storage operations, PDF
inspection/extraction, OCR, chunking, embedding batches/queries, lexical/vector search,
reranking, graph nodes, guardrails, generation and citations. SQL outbox traceparent
links API upload to worker execution. By default, user/document identifiers and text
are excluded from exported traces.
The default sample ratio is 10%; use `TELEMETRY_SAMPLE_RATIO=1` for acceptance.
Export queues are bounded to 512 spans per processor. Unavailable telemetry can drop
traces without failing chat. Worker and dispatcher health still use Redis heartbeats.
Host resource utilization, queue depth, storage capacity and production alerts require
separate platform monitoring. Inspect durable SQL job states for ingestion recovery.

Create a project in [Langfuse Cloud](https://cloud.langfuse.com/), then create a project
API key pair under Settings. The [Hobby plan](https://langfuse.com/pricing) is free with
usage limits. Copy the generated API key snippet to `.env` and add the project ID
from the project URL (`/project/<id>/...`). For example:

```dotenv
LANGFUSE_BASE_URL=https://cloud.langfuse.com
LANGFUSE_PROJECT_ID=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_EXPORT_CONSENT=true
LANGFUSE_CAPTURE_CONTENT=false
LANGFUSE_ENABLED=true
TELEMETRY_ENABLED=true
TELEMETRY_SAMPLE_RATIO=1
```

Use your project's actual region URL and values. Run configure_security again
and recreate API/worker using `docker compose up -d --build`. Keep credentials in
the ignored environment file. This integration exports model identity, prompt version,
latency, usage and bounded decisions by default.

### Optional chat input and output capture

Set `LANGFUSE_CAPTURE_CONTENT=true` in `.env` to export authorized chat questions,
rewritten queries, selected source excerpts, committed responses, and a conversation
UUID as the Langfuse session ID. Filter the Tracing table by name `chat.end_to_end`
to see question/answer pairs, `graph.rewrite` for rewritten queries, or `graph.select`
for selected evidence. Use Sessions to group consecutive turns. The application uses
manual capture after authorization; SQL, headers, authentication requests, full files,
and provider exception text remain excluded. Known configured credentials and common
token patterns are redacted, but arbitrary sensitive document content may still appear.
Limit project access to authorized operators. Application deletion does not remove
historical copies in Langfuse; apply the hosted project's deletion/retention controls.
Changing the flag to false and recreating API stops future chat content export.
Existing observations cannot be populated retroactively by toggling this flag.
The exporter uses the [Langfuse v4 OTLP contract](https://langfuse.com/integrations/native/opentelemetry)
with Bearer authentication, project ID and ingestion version 4. Verify online delivery
with `uv run python -m scripts.verify_langfuse`. The script sends a synthetic span and
polls the hosted observations API for its exact trace ID. See the measured result in
`evaluation/release/langfuse.json`. View traces in the Langfuse project dashboard.
For a live application check, run:

```powershell
uv run python -m scripts.release_acceptance --verify-langfuse --output evaluation/release/langfuse-application-retry.json
```

This invokes Gemini on public synthetic PDFs and may incur provider charges. The
2026-12-24 rerun verified all five ingestion traces and all five generation traces
with their graph citation-verification nodes. API responses include `X-Trace-ID` when
sampled, so an operator can locate the corresponding trace online.
Prices in `LLM_INPUT_PRICE_PER_MILLION` and `LLM_OUTPUT_PRICE_PER_MILLION` must match
the selected provider/model/tier; empty values intentionally hide cost estimates.
