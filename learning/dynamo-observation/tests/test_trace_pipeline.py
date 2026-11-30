import gzip
import json
from pathlib import Path

import pytest

from trace_pipeline import build_dataset


def native(request_id="r1", received=1000, block_size=64, hashes=None):
    return {
        "schema": "dynamo.request.trace.v1",
        "event_type": "request_end",
        "event_time_unix_ms": received + 20,
        "request": {
            "request_id": request_id,
            "request_received_ms": received,
            "output_tokens": 4,
            "replay": {
                "trace_block_size": block_size,
                "input_length": 128,
                "input_sequence_hashes": hashes or [14879255164371896291, 2],
            },
        },
    }


def write_jsonl(path: Path, rows):
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def test_build_dataset_joins_otel_and_preserves_large_hash(tmp_path):
    native_path = tmp_path / "native.jsonl"
    otel_path = tmp_path / "otel.jsonl"
    write_jsonl(native_path, [native()])
    write_jsonl(
        otel_path,
        [{"trace_id": "t1", "span_id": "s1", "attributes": {"request_id": "r1"}}],
    )

    result = build_dataset(
        [native_path], [otel_path], tmp_path / "out", {"image_digest": "sha256:x"}
    )

    assert result["qualifying"] is True
    assert result["native_request_count"] == 1
    assert result["otel_joined_request_count"] == 1
    manifest = json.loads((tmp_path / "out" / "dataset-manifest.json").read_text())
    assert manifest["artifacts"]["capture.jsonl.gz"]["sha256"]
    with gzip.open(tmp_path / "out" / "capture.jsonl.gz", "rt") as f:
        assert (
            json.loads(f.readline())["request"]["replay"]["input_sequence_hashes"][0]
            == 14879255164371896291
        )


def test_invalid_duplicate_and_mixed_block_size_are_non_qualifying(tmp_path):
    native_path = tmp_path / "native.jsonl"
    write_jsonl(
        native_path,
        [native(), native(), native("r2", block_size=32, hashes=[1, 2, 3, 4])],
    )

    result = build_dataset([native_path], [], tmp_path / "out", {})

    assert result["qualifying"] is False
    assert "duplicate_request_id" in result["reasons"]
    assert "mixed_trace_block_size" in result["reasons"]


def test_bad_hash_count_is_rejected(tmp_path):
    native_path = tmp_path / "native.jsonl"
    write_jsonl(native_path, [native(hashes=[1])])

    with pytest.raises(ValueError, match="hash count"):
        build_dataset([native_path], [], tmp_path / "out", {})
