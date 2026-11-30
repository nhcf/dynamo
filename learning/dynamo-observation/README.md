# Dynamo trace dataset pipeline

`trace_pipeline.py` freezes the two observability signals used by optimization
experiments.

## Stage 1 test-environment runbook

Stage 1 is limited to collecting native Frontend request traces as JSONL and
proving that the captured file is admissible for replay. OTel spans are optional
correlation data and are not the replay source.

Use the ACK test cluster only for this runbook:

```bash
export KUBECONFIG=/Users/lucy/Documents/Code/gitlab/nhi-data-validator/kube-config/ack-LB97i2CZNR.kubeconfig
kubectl config current-context
```

The test ClickHouse HTTP endpoint is `http://10.200.44.12:31168`. ClickHouse is
used for read-only verification and dataset metadata. Do not put the password in
this repository or in a command recorded in shell history.

The native capture requires the request-trace feature and a sink that can be
read back by the staging job. For a persistent Frontend, configure at least:

```yaml
env:
  - name: DYN_REQUEST_TRACE
    value: "1"
  - name: DYN_REQUEST_TRACE_RECORDS
    value: request_end
  - name: DYN_REQUEST_TRACE_SINKS
    value: s3
  - name: DYN_REQUEST_TRACE_S3_BUCKET
    valueFrom: {secretKeyRef: {name: request-trace-store, key: bucket}}
  - name: DYN_REQUEST_TRACE_S3_PREFIX
    value: optimization/stage1/frontend
```

Before applying the change, verify that the image was built with
`request-trace-s3` and that the pod identity can write and read the configured
prefix. After one controlled request, verify `Request trace sinks ready` in the
Frontend log, download the resulting JSONL.GZ object, and check that every
selected row has `schema=dynamo.request.trace.v1`, `event_type=request_end`, and
the complete `request.replay` fields.

Freeze the downloaded object with:

```bash
python3 learning/dynamo-observation/trace_pipeline.py build \
  --native /staging/request-trace/*.jsonl.gz \
  --output /staging/datasets/stage1-<run-id> \
  --metadata /staging/deployment-metadata.json
```

Stage 1 passes only when the command exits successfully, the quality report is
qualifying, the native request count matches the controlled request window, and
the resulting `capture.jsonl.gz` can be loaded by the selected replay runner.

### Fast MVP with local disk

For a short test window, use the Frontend container's writable `/tmp` directory
and download the file before the Pod is restarted. This avoids provisioning S3
credentials and does not require ClickHouse for the replay path:

```yaml
env:
  - name: DYN_REQUEST_TRACE
    value: "1"
  - name: DYN_REQUEST_TRACE_RECORDS
    value: request_end
  - name: DYN_REQUEST_TRACE_SINKS
    value: file
  - name: DYN_REQUEST_TRACE_FILE_PATH
    value: /tmp/dynamo-request-trace.jsonl
  - name: DYN_REQUEST_TRACE_FILE_FORMAT
    value: jsonl
  - name: DYN_REQUEST_TRACE_FILE_FLUSH_INTERVAL_MS
    value: "1000"
```

After sending the controlled requests, find the active Frontend Pod and copy
the file to a staging directory:

```bash
export TRACE_POD=$(kubectl -n nhss-job get pods --no-headers \
  | awk '/dynamo-qwen38-27b-mixed-demo.*frontend/ && $3 == "Running" {print $1; exit}')
mkdir -p /staging/request-trace
kubectl -n nhss-job cp \
  "$TRACE_POD:/tmp/dynamo-request-trace.jsonl" \
  /staging/request-trace/dynamo-request-trace.jsonl
```

Run `trace_pipeline.py build` with the downloaded JSONL. Use a PVC mounted at
`/var/lib/dynamo/request-trace` when the capture must survive a Pod restart. The
local file sink is a short-window MVP and should be replaced by S3 before a
long-running or production capture.

### Download the native JSONL

The S3 bucket name is held in the Kubernetes Secret referenced by
`DYN_REQUEST_TRACE_S3_BUCKET`. The sink writes objects below the configured
prefix using date, pod, run, and sequence components. Read the bucket name
without printing the Secret data:

```bash
export TRACE_NAMESPACE=nhss-job
export TRACE_SECRET=request-trace-store
export TRACE_BUCKET=$(kubectl -n "$TRACE_NAMESPACE" get secret "$TRACE_SECRET" \
  -o jsonpath='{.data.bucket}' | base64 --decode)
export TRACE_PREFIX=optimization/stage1/frontend
export TRACE_DATE=2026/11/25
```

If the local environment has the same object-store credentials as the Frontend
Pod, list and download the capture with the AWS CLI:

```bash
aws s3 ls "s3://$TRACE_BUCKET/$TRACE_PREFIX/$TRACE_DATE/"
mkdir -p /staging/request-trace
aws s3 cp "s3://$TRACE_BUCKET/$TRACE_PREFIX/$TRACE_DATE/" \
  /staging/request-trace/ --recursive --exclude '*' --include '*.jsonl.gz'
```

When credentials are available only through the Pod identity, run the same
commands from an approved utility Pod in `nhss-job`, or copy the objects through
the platform's object-store tooling. The ClickHouse endpoints do not contain the
native JSONL files.

## Capture contract

Enable native replay records on the serving frontend. For a persistent deployment,
build the image with the `request-trace-s3` feature and configure credentials through
the pod identity or the provider chain.

```yaml
env:
  - name: DYN_REQUEST_TRACE
    value: "1"
  - name: DYN_REQUEST_TRACE_RECORDS
    value: request_end,router_selection
  - name: DYN_REQUEST_TRACE_SINKS
    value: s3
  - name: DYN_REQUEST_TRACE_S3_BUCKET
    valueFrom: {secretKeyRef: {name: request-trace-store, key: bucket}}
  - name: DYN_REQUEST_TRACE_S3_PREFIX
    value: optimization/mixed
  - name: OTEL_EXPORT_ENABLED
    value: "true"
  - name: OTEL_EXPORTER_OTLP_TRACES_ENDPOINT
    value: http://otel-collector.nhi.svc.cluster.local:4317
  - name: OTEL_SERVICE_NAME
    value: dynamo-trace-demo-mixed-frontend
```

The S3 sink is the replay source. Standard OTel traces continue through the
existing collector and ClickHouse path. Do not route native records through the
OTel log pipeline for replay because LogRecord conversion can truncate payloads and
loses the native schema contract.

## Freeze a dataset

Export native JSONL or JSONL.GZ objects and OTLP-exported span JSONL files into a
private staging directory, then run:

```bash
python3 learning/dynamo-observation/trace_pipeline.py build \
  --native /staging/request-trace/*.jsonl.gz \
  --otel /staging/otel/*.jsonl \
  --output /staging/datasets/mixed-2026-11-24 \
  --metadata /staging/deployment-metadata.json
```

The command writes `capture.jsonl.gz`, `otel-spans.jsonl.gz`,
`quality-report.json`, and `dataset-manifest.json`. Exit code 2 means the window is
not qualifying. Typical causes are duplicate request IDs, mixed KV block sizes, or
an empty native stream. OTel join coverage is reported but does not replace native
replay validation.

## Replay

The native artifact is directly consumable by AISimulate:

```yaml
traffic:
  source:
    type: trace
    format: dynamo
    paths: [/staging/datasets/mixed-2026-11-24/capture.jsonl.gz]
  load: {type: trace_timestamps, speedup: 1.0}
```

Add the engine and router sections required by the target deployment. A minimal
single-worker sanity configuration is:

```yaml
engine:
  mode: aggregated
  model: <model-id>
  hardware: h200_sxm
  backend: sglang
  context_length: max
  workers:
    aggregated:
      parallelism: {replicas: 1, tensor: 1, pipeline: 1, attention_data: 1, moe_tensor: 1, moe_expert: 1}
      scheduler: {max_batched_tokens: 8192, max_sequences: 256}
      kv_cache: {block_size: 64, prefix_caching: true, capacity: {type: default, memory_fraction: 0.9}}
      timing: {type: default}
router:
  policy: round_robin
planner: {policy: disabled}
```

Save this as `/staging/datasets/stage1-<run-id>/replay.yaml`, then run:

```bash
aisimulate predict \
  --stack dynamo \
  --config /staging/datasets/stage1-<run-id>/replay.yaml \
  --output-dir /staging/datasets/stage1-<run-id>/prediction
```

The replay result is valid only when the command exits successfully and the
output is stored beside the dataset manifest. Record the model, tokenizer,
backend, hardware, block size, image digest, and the SHA-256 of `prediction.json`.

Use the same model, tokenizer, block size, image digest, and GPU budget for baseline
and candidate runs. Store the resulting `prediction.json` beside the manifest and
include its SHA-256 in the experiment record.

## Current ACK evidence

The tested `dynamo-sglang-runtime:1.4.1-amd64` frontend emitted four native
`request_end` records when the temporary smoke pod enabled stderr tracing. Repeated
prefix requests reported 300 cached tokens. The existing `nhi-vector-agg-traces`
service writes standard traces to the `llm_observability.llm_traces_otlp` ClickHouse
table. These checks validate plumbing, not production retention or credentials.
