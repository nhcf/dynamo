#!/usr/bin/env python3
"""Freeze Dynamo request traces and correlated OTel spans for replay."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

SCHEMA = "dynamo.request.trace.v1"
CRI_PREFIX = re.compile(r"^(?:[^ ]+ )?(?:stdout|stderr) F ")


def _open(path: Path):
    return (
        gzip.open(path, "rt", encoding="utf-8")
        if path.suffix == ".gz"
        else path.open(encoding="utf-8")
    )


def _rows(paths: Iterable[Path]):
    for path in paths:
        with _open(Path(path)) as stream:
            for line_no, line in enumerate(stream, 1):
                text = CRI_PREFIX.sub("", line.strip())
                if not text:
                    continue
                try:
                    row = json.loads(text)
                except json.JSONDecodeError:
                    # CRI and structured logging prefixes can precede the JSON.
                    try:
                        start, end = text.find("{"), text.rfind("}")
                        if start < 0 or end <= start:
                            raise ValueError
                        row = json.loads(text[start : end + 1])
                    except (json.JSONDecodeError, ValueError) as exc:
                        raise ValueError(f"invalid JSON at {path}:{line_no}") from exc
                if isinstance(row, dict) and isinstance(row.get("event"), dict):
                    row = row["event"]
                yield row


def _native(rows):
    for row in rows:
        if row.get("schema") != SCHEMA or row.get("event_type") != "request_end":
            continue
        request = row.get("request") or {}
        replay = request.get("replay") or {}
        required = (
            request.get("request_id"),
            request.get("request_received_ms"),
            replay,
        )
        if not all(required):
            continue
        block_size = replay.get("trace_block_size")
        input_length = replay.get("input_length")
        hashes = replay.get("input_sequence_hashes")
        if (
            not isinstance(block_size, int)
            or not isinstance(input_length, int)
            or not isinstance(hashes, list)
        ):
            raise ValueError("native replay fields have invalid types")
        expected = (input_length + block_size - 1) // block_size
        if len(hashes) != expected:
            raise ValueError(
                f"hash count {len(hashes)} does not match input length {input_length} and block size {block_size}"
            )
        yield row


def _request_id(span):
    attrs = span.get("attributes") or span.get("resource", {}).get("attributes") or {}
    for key in ("request_id", "dynamo.request_id", "http.request_id", "x_request_id"):
        value = attrs.get(key)
        if isinstance(value, dict):
            value = value.get("stringValue") or value.get("intValue")
        if value is not None:
            return str(value)
    return span.get("request_id")


def _artifact(path: Path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": path.name, "sha256": digest, "bytes": path.stat().st_size}


def _write_gz(path: Path, rows):
    payload = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
        for row in rows
    ).encode("utf-8")
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=6, mtime=0) as stream:
            stream.write(payload)


def build_dataset(native_paths, otel_paths, output_dir, metadata=None):
    """Build immutable replay and OTel artifacts and return the quality summary."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    native_rows = list(_native(_rows(native_paths)))
    request_ids = [row["request"]["request_id"] for row in native_rows]
    reasons = []
    if len(request_ids) != len(set(request_ids)):
        reasons.append("duplicate_request_id")
    block_sizes = {row["request"]["replay"]["trace_block_size"] for row in native_rows}
    if len(block_sizes) > 1:
        reasons.append("mixed_trace_block_size")
    otel_rows = list(_rows(otel_paths))
    otel_ids = {_request_id(row) for row in otel_rows}
    otel_ids.discard(None)
    joined = sum(request_id in otel_ids for request_id in set(request_ids))
    _write_gz(output / "capture.jsonl.gz", native_rows)
    _write_gz(output / "otel-spans.jsonl.gz", otel_rows)
    summary = {
        "schema_version": "dynamo.optimization.dataset.v1",
        "qualifying": not reasons and bool(native_rows),
        "reasons": reasons,
        "native_request_count": len(native_rows),
        "otel_span_count": len(otel_rows),
        "otel_joined_request_count": joined,
        "otel_join_coverage": joined / len(set(request_ids)) if request_ids else 0.0,
        "trace_block_sizes": sorted(block_sizes),
        "metadata": metadata or {},
        "artifacts": {
            "capture.jsonl.gz": _artifact(output / "capture.jsonl.gz"),
            "otel-spans.jsonl.gz": _artifact(output / "otel-spans.jsonl.gz"),
        },
    }
    (output / "quality-report.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )
    summary["artifacts"]["quality-report.json"] = _artifact(
        output / "quality-report.json"
    )
    (output / "dataset-manifest.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--native", nargs="+", type=Path, required=True)
    build.add_argument("--otel", nargs="*", type=Path, default=[])
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--metadata", type=Path)
    args = parser.parse_args()
    metadata = json.loads(args.metadata.read_text()) if args.metadata else {}
    result = build_dataset(args.native, args.otel, args.output, metadata)
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["qualifying"] else 2)


if __name__ == "__main__":
    main()
