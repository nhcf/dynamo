# Dynamo Request Trace and OTel Replay Design

## Intent

Provide the optimization plan with a reproducible workload dataset built from two
signals captured from the same serving window. Dynamo `dynamo.request.trace.v1`
records are the replay authority because they contain arrival time, token counts,
KV block size, and sequence-aware hashes. Standard OTel traces are retained as
diagnostic evidence and joined to requests for stage timing, errors, and topology.

## Goals

- Capture and freeze native request records and OTel spans with one window manifest.
- Validate completeness, duplicate request IDs, block/hash consistency, and join coverage.
- Keep raw immutable JSONL.GZ objects separate from ClickHouse metadata and summaries.
- Produce an AISimulate/DynoSim `dynamo` trace input without inventing KV hashes.
- Make every replay result traceable to source hashes, deployment digest, and config.

## Non-goals

The first implementation does not store prompt bodies, execute tools during replay,
or infer token counts and KV hashes from ordinary OTel spans.

## Architecture

Frontend pods emit native request traces to the configured S3 sink and standard OTel
traces to the existing OTLP collector. A batch builder downloads both immutable
streams, parses CRI/JSON wrappers, joins OTel spans using request ID attributes and
W3C trace IDs where available, and writes `capture.jsonl.gz`, `otel-spans.jsonl.gz`,
`dataset-manifest.json`, and `quality-report.json`. ClickHouse receives only the
manifest, request index, and experiment summaries. Replay consumes the native trace
file through `aisimulate predict --stack dynamo`.

## Data rules

- `request_end` is the only required native event. `request_payload` is opt-in and
  must be explicitly marked as sensitive.
- `request_received_ms` is the arrival clock. `event_time_unix_ms` is completion time.
- OTel data never substitutes for missing replay fields. Missing joins are reported.
- Any duplicate native request ID, mixed block size, invalid hash count, truncated
  line, or parser loss makes the window non-qualifying until reviewed.
- Raw objects are immutable and addressed by SHA-256. Retention and credentials are
  deployment configuration, not code defaults.

## Acceptance

The ACK validation must show initialized native sinks, successful OTLP export, equal
request counts for the smoke window, a manifest with nonzero OTel join coverage, and
a successful DynoSim load of the generated native trace.
