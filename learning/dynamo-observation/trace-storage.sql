-- Metadata/index tables for the optimization trace pipeline.
-- Raw request and OTel bodies remain immutable objects in object storage.
CREATE TABLE IF NOT EXISTS optimization_trace_datasets (
  dataset_id String,
  created_at DateTime64(3),
  source_window_start DateTime64(3),
  source_window_end DateTime64(3),
  model_revision LowCardinality(String),
  image_digest String,
  native_request_count UInt64,
  otel_span_count UInt64,
  otel_join_coverage Float64,
  qualifying Bool,
  manifest_sha256 String,
  object_prefix String,
  quality_reasons Array(String)
) ENGINE = MergeTree
ORDER BY (model_revision, created_at, dataset_id);

CREATE TABLE IF NOT EXISTS optimization_trace_requests (
  dataset_id String,
  request_id String,
  request_received_ms UInt64,
  input_length UInt64,
  output_tokens UInt64,
  trace_block_size UInt32,
  cached_tokens Nullable(UInt64),
  trace_id Nullable(String),
  worker_id Nullable(UInt64),
  otel_span_count UInt32
) ENGINE = MergeTree
ORDER BY (dataset_id, request_received_ms, request_id);

CREATE TABLE IF NOT EXISTS optimization_experiment_runs (
  experiment_id String,
  dataset_id String,
  candidate_id String,
  started_at DateTime64(3),
  image_digest String,
  config_sha256 String,
  result_object String,
  valid Bool,
  throughput_tokens_per_second Float64,
  p95_ttft_ms Float64,
  p95_tpot_ms Float64,
  error_rate Float64
) ENGINE = MergeTree
ORDER BY (dataset_id, started_at, candidate_id);
