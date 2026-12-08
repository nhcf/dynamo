#!/usr/bin/env python3
"""Build the local model SLA report from read-only Higress Loki data."""

import argparse
import hashlib
import json
import math
import os
import re
import shlex
import time
from collections import Counter
from datetime import date, datetime
from datetime import time as civil_time
from datetime import timedelta
from html import escape
from html.parser import HTMLParser
from itertools import chain
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from report_scenarios import MODELS as ROUTE_MODELS
from report_scenarios import credential_values, scenario_config

SHANGHAI = ZoneInfo("Asia/Shanghai")
NANOSECONDS = 10**9
HOUR = 3600 * NANOSECONDS
PAGE_SIZE = 5000
REQUEST_AVAILABILITY_TARGET = 0.995
LATENCY_TARGET = 0.95
PASSED = "达标"
FAILED = "未达标"
UNDETERMINED = "暂无法判定"
GRAFANA_URL = "http://isg.fed.zhejianglab.org/grafana"
LOKI_UID = "fg3rvth6eufi8d"
HTTP_SCOPE = r"^/maas/v1/(chat/completions|messages)([?].*)?$"
FIELDS = (
    "rid route_name response_code response_flags detail rt first total n "
    "reason done first_valid last_valid"
).split()


def build_query(routes=ROUTE_MODELS, credentials=None):
    route_pattern = "|".join(re.escape(route) for route in routes)
    selector = (
        '{filename="/var/log/proxy/access.log",authority="i-nhi.zhejianglab.org",'
        f'method="POST",route_name=~{json.dumps(route_pattern)}}}'
    )
    outer = (
        ' | json p="path",rid="request_id",ai="ai_log",detail="response_code_details"'
    )
    outer += f' | p=~"{HTTP_SCOPE}"'
    fields = FIELDS
    if credentials:
        # Loki exposes only the configured reference in the projection.
        outer += ' | json gateway_key="authorization" | label_format gateway_scope=`'
        for ref, value in credentials.items():
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", ref):
                raise ValueError("业务凭据引用格式无效")
            outer += '{{if or (eq .gateway_key "' + value + '")'
            outer += ' (eq .gateway_key "Bearer ' + value + '")}}' + ref + "{{else}}"
        outer += "{{end}}" * len(credentials) + "` | drop gateway_key"
        fields = [*FIELDS, "gateway_scope"]
    inner = (
        ' | line_format "{{.ai}}"'
        ' | json rt="response_type",first="llm_first_token_duration",'
        'total="llm_service_duration",n="output_token",reason="finish_reason",'
        'done="stream_completed",first_valid="first_valid_output_ms",'
        'last_valid="last_valid_output_ms"'
    )
    format_string = " ".join("%q" for _ in fields)
    attributes = " ".join("." + field for field in fields)
    projection = f' | line_format `{{{{printf "{format_string}" {attributes}}}}}`'
    return selector + outer + inner + projection + " | keep filename"


def fetch_page(base_url, query, start, end):
    for attempt in range(3):
        try:
            params = urlencode(
                {
                    "start": start,
                    "end": end,
                    "query": query,
                    "limit": PAGE_SIZE,
                    "direction": "forward",
                }
            )
            url = f"{base_url}/loki/api/v1/query_range?{params}"
            with urlopen(url, timeout=65) as response:
                payload = json.load(response)
            if payload["status"] != "success" or payload.get("isPartial"):
                raise ValueError("Loki response was unsuccessful or partial")
            results = payload["data"]["result"]
            return sorted(
                (int(ts), line) for group in results for ts, line in group["values"]
            )
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"Loki HTTP {error.code}") from None
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** (attempt + 1))
    raise RuntimeError("page retry loop ended without a response")


def number(value):
    if not value:
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) and parsed >= 0 else None


def blank():
    return {
        "logs": Counter(),
        "http_status": Counter(),
        "ttft_estimate": Counter(),
        "tpot_estimate": Counter(),
        "strict_timing_fields": Counter(),
    }


def is_reset(flags, detail):
    known = {"UF", "UR", "UC", "UT", "LR", "URX", "SI"}
    return bool(known.intersection(flags.split(","))) or detail.startswith(
        "upstream_reset"
    )


def aggregate(record, row, limit, ttft_limit=5000, samples=None):
    (
        _,
        route,
        status,
        flags,
        detail,
        kind,
        first,
        total,
        tokens,
        reason,
        done,
        first_valid,
        last_valid,
    ) = record
    first, total, tokens = map(number, (first, total, tokens))
    strict_first, strict_last = map(number, (first_valid, last_valid))
    status_ok = status.isdigit() and len(status) == 3 and status.startswith("2")
    reset = is_reset(flags, detail)
    if kind == "normal":
        row["logs"]["non_stream_requests"] += 1
        return
    if kind != "stream":
        row["logs"]["unknown_response_type"] += 1
        return
    row["logs"]["stream_requests"] += 1
    row["strict_timing_fields"]["first_valid"] += strict_first is not None
    row["strict_timing_fields"]["last_valid"] += strict_last is not None
    row["strict_timing_fields"]["explicit_terminal_field"] += bool(reason or done)
    if first is None:
        row["ttft_estimate"]["unmeasurable"] += 1
    else:
        row["ttft_estimate"]["denominator"] += 1
        row["ttft_estimate"]["within_threshold"] += first <= ttft_limit
        if samples is not None:
            samples["ttft"].append(first)

    if not status_ok or reset or flags != "-":
        row["tpot_estimate"]["excluded_gateway_error_or_flag"] += 1
    elif tokens is not None and tokens.is_integer() and tokens < 2:
        row["tpot_estimate"]["excluded_under_two_tokens"] += 1
    elif (
        first is None
        or total is None
        or total < first
        or tokens is None
        or not tokens.is_integer()
    ):
        row["tpot_estimate"]["unmeasurable"] += 1
    else:
        tpot = (total - first) / (tokens - 1)
        row["tpot_estimate"]["denominator"] += 1
        row["tpot_estimate"]["within_threshold"] += tpot <= limit
        if samples is not None:
            samples["tpot"].append(tpot)


def scenario_rows(config):
    """Create the nested snapshot and exclusive route assignments."""
    businesses, assignments = [], {}
    scene_keys = set()
    for business in config:
        scenes = []
        businesses.append(
            {"id": business["id"], "name": business["name"], "scenes": scenes}
        )
        for scene in business["scenes"]:
            scene_key = (business["id"], scene["id"])
            if scene_key in scene_keys:
                raise ValueError("业务场景标识重复")
            scene_keys.add(scene_key)
            rows = []
            scenes.append(
                {
                    **{
                        key: scene[key] for key in ("id", "name", "description", "kind")
                    },
                    "rows": rows,
                }
            )
            if "http_metric" in scene:
                scenes[-1]["http_metric"] = scene["http_metric"]
            scene_models = set()
            for route, credential, overrides in scene["models"]:
                model = overrides.get("model", ROUTE_MODELS.get(route))
                if (
                    not model
                    or model in scene_models
                    or (route, credential) in assignments
                ):
                    raise ValueError("业务场景模型或流量规则重复、缺失")
                scene_models.add(model)
                row = {
                    "model": model,
                    "route": route,
                    "slo": {
                        **scene["slo"],
                        **{
                            key: value
                            for key, value in overrides.items()
                            if key != "model"
                        },
                    },
                    "traffic": {"credential": credential},
                    **blank(),
                }
                rows.append(row)
                assignments[route, credential] = row
    for (route, credential), row in assignments.items():
        if credential is None:
            row["traffic"]["excluded_credentials"] = sorted(
                ref
                for candidate, ref in assignments
                if candidate == route and ref is not None
            )
    return businesses, assignments


def percentile(samples, percent):
    ordered = sorted(samples)
    if not ordered:
        return None
    return ordered[math.ceil(len(ordered) * percent / 100) - 1]


def collect(day, base_url, config=None):
    """Collect a full Shanghai business day and return aggregate counters."""
    start = datetime.combine(day, civil_time(), SHANGHAI)
    end = datetime.combine(day + timedelta(days=1), civil_time(), SHANGHAI)
    start_ns = int(start.timestamp()) * NANOSECONDS
    end_ns = int(end.timestamp()) * NANOSECONDS
    effective, policy = scenario_config(day) if config is None else config
    if policy:
        businesses, rows = scenario_rows(policy)
    else:
        rows = {
            (route, None): {"route": route, "model": model, **blank()}
            for route, model in ROUTE_MODELS.items()
        }
    refs = sorted({ref for _, ref in rows if ref is not None})
    credentials = credential_values(refs) if refs else {}
    query = build_query(dict.fromkeys(route for route, _ in rows), credentials)
    samples = {key: {"ttft": [], "tpot": []} for key in rows} if policy else {}
    requests = {}
    conflicting_assignments = {}
    pages = 0
    for hour_start in range(start_ns, end_ns, HOUR):
        hour_end = hour_start + HOUR
        cursor = hour_start
        while cursor < hour_end:
            entries = fetch_page(base_url, query, cursor, hour_end)
            pages += 1
            boundary = entries[-1][0] if len(entries) == PAGE_SIZE else hour_end
            if boundary <= cursor:
                raise RuntimeError("Loki page is saturated at a single timestamp")
            for ts, line in entries:
                if ts >= boundary:
                    break
                record = tuple(shlex.split(line))
                if len(record) != len(FIELDS) + bool(credentials):
                    raise ValueError("unexpected Loki projection width")
                credential = record[-1] if credentials else None
                record = record[: len(FIELDS)]
                rid, route, status, *_ = record
                key = (route, credential)
                if key not in rows:
                    key = (route, None)
                if key not in rows:
                    continue
                row = rows[key]
                row["logs"]["entries"] += 1
                row["http_status"][status] += 1
                if not rid:
                    row["logs"]["missing_request_id"] += 1
                    continue
                previous = requests.get(rid)
                if previous is not None:
                    row["logs"]["duplicate_request_id_entries"] += 1
                    previous_key, previous_record = previous
                    if record[1:] != previous_record[1:] or key != previous_key:
                        conflicting_assignments.setdefault(rid, set()).update(
                            (key, previous_key)
                        )
                requests[rid] = key, record
            cursor = boundary
        hour_number = (hour_start - start_ns) // HOUR + 1
        if hour_number % 6 == 0:
            print(f"{day}: hours={hour_number} pages={pages}", flush=True)

    for rid, (key, record) in requests.items():
        if rid in conflicting_assignments:
            for affected in conflicting_assignments[rid]:
                rows[affected]["logs"]["conflicting_request_id"] += 1
            continue
        row = rows[key]
        row["logs"]["unique_unambiguous_requests"] += 1
        slo = row.get("slo", {})
        limit = slo.get("tpot_ms", 200 if row["model"] == "Kimi-K3" else 50)
        aggregate(record, row, limit, slo.get("ttft_ms", 5000), samples.get(key))
    requests.clear()
    summary = {
        "business_date": day.isoformat(),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "generated_at": datetime.now(SHANGHAI).isoformat(timespec="seconds"),
        "gateway_key_exclusion_applied": False,
        "loki_pages": pages,
    }
    for key, row in rows.items():
        if row["logs"]["entries"] != sum(row["http_status"].values()):
            raise ValueError("HTTP status counts do not match raw entries")
        classified = sum(
            row["logs"][key]
            for key in (
                "stream_requests",
                "non_stream_requests",
                "unknown_response_type",
            )
        )
        if row["logs"]["unique_unambiguous_requests"] != classified:
            raise ValueError("response types do not match de-duplicated requests")
        if "percentile" in row.get("slo", {}):
            for metric, values in samples[key].items():
                row[f"{metric}_estimate"]["p95"] = percentile(
                    values, row["slo"]["percentile"]
                )
    if policy:
        for business in businesses:
            model_samples = [
                samples[row["route"], row["traffic"]["credential"]]
                for scene in business["scenes"]
                for row in scene["rows"]
            ]
            business["streaming_summary"] = {}
            for metric in ("ttft", "tpot"):
                observations = chain.from_iterable(
                    values[metric] for values in model_samples
                )
                business["streaming_summary"][metric] = {
                    "p95": percentile(observations, 95),
                    "denominator": sum(len(values[metric]) for values in model_samples),
                }
        summary["scenario_effective_from"] = effective.isoformat()
        summary["businesses"] = businesses
    else:
        summary["rows"] = list(rows.values())
    return summary


def estimate(values):
    denominator = values.get("denominator", 0)
    numerator = values.get("within_threshold", 0)
    if not denominator:
        return "—<small>无可用观测</small>"
    ratio = numerator / denominator
    return f"<strong>{ratio:.2%}</strong><small>{numerator:,} / {denominator:,} 个请求</small>"


def count(values, name):
    return f"{values.get(name, 0):,}"


def metric_result(value, target, maximum=False):
    """Apply a target only to an eligible, unrounded observation."""
    if value is None:
        return {"status": UNDETERMINED, "reason": "无有效样本"}
    passed = value <= target if maximum else value >= target
    return {"status": PASSED if passed else FAILED, "reason": None}


def combined_status(statuses):
    """A confirmed failure takes precedence over missing observations."""
    if FAILED in statuses:
        return FAILED
    if statuses and all(status == PASSED for status in statuses):
        return PASSED
    return UNDETERMINED


def overall_result(metrics):
    return combined_status([metric["status"] for metric in metrics.values()])


def status_badge(status):
    css = {PASSED: "status-pass", FAILED: "status-fail", UNDETERMINED: "status-pending"}
    return f'<span class="status {css[status]}">{status}</span>'


def metric_badge(result):
    reason = result["reason"]
    explanation = f"<small>{escape(reason)}</small>" if reason else ""
    return f'<div class="metric-status">{status_badge(result["status"])}{explanation}</div>'


def http_class_count(status_counts, prefix):
    return sum(
        count
        for code, count in status_counts.items()
        if len(code) == 3 and code.startswith(prefix)
    )


def request_availability(status_counts):
    failures = http_class_count(status_counts, "5")
    available = http_class_count(status_counts, "2") + http_class_count(
        status_counts, "3"
    )
    valid_requests = available + failures
    return {
        "numerator": available,
        "denominator": valid_requests,
        "failures_5xx": failures,
        "ratio": available / valid_requests if valid_requests else None,
    }


def http_rate_cell(count, entries):
    if not entries:
        return "—<small>无记录</small>"
    return f"<strong>{count / entries:.2%}</strong><small>{count:,} / {entries:,} 条</small>"


def rate_limit_rows(rows):
    affected = [
        (row["model"], row["http_status"]["429"], row["logs"]["entries"])
        for row in rows
        if row["http_status"].get("429")
    ]
    affected.sort(key=lambda item: (-item[1], item[0]))
    if not affected:
        return '<tr><td colspan="4">本期无匹配的 429 日志</td></tr>'
    return "".join(
        f'<tr><th scope="row">{escape(model)}</th><td>{count:,}</td>'
        f'<td>{entries:,}</td><td class="http-429"><strong>{count / entries:.2%}</strong></td></tr>'
        for model, count, entries in affected
    )


def report_groups(data):
    if "businesses" not in data:
        yield "", "", {
            "id": "",
            "name": "",
            "description": "",
            "kind": "attainment",
            "rows": data["rows"],
        }
        return
    for business in sorted(
        data["businesses"], key=lambda business: business["id"] != "lab"
    ):
        for scene in business["scenes"]:
            yield business["id"], business["name"], scene


def http_sli_anchor(business_id, scene_id, model):
    identity = json.dumps([business_id, scene_id, model], separators=(",", ":"))
    return "http-sli-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def http_sli_key(scene):
    """Get the model HTTP objective, including for older inline snapshots."""
    return scene.get(
        "http_metric",
        "request_success" if scene["kind"] == "percentile" else "request_availability",
    )


def render_group(group_rows, kind, group_name, business_id, scene_id, http_key):
    group_rows.sort(key=lambda row: (-row["logs"].get("entries", 0), row["model"]))
    rows = []
    audit = []
    for row in group_rows:
        model = escape(row["model"])
        audit_model = f"{escape(group_name)} · {model}" if group_name else model
        logs, http = row["logs"], row["http_status"]
        entries = logs.get("entries", 0)
        http_ok = http_class_count(http, "2")
        http_ratio = http_ok / entries if entries else None
        availability = request_availability(http)
        limit = 200 if row["model"] == "Kimi-K3" else 50
        slo = row.get(
            "slo",
            {
                "http_min": REQUEST_AVAILABILITY_TARGET,
                "ttft_min": LATENCY_TARGET,
                "tpot_min": LATENCY_TARGET,
                "ttft_ms": 5000,
                "tpot_ms": limit,
            },
        )
        percentile_mode = kind == "percentile"
        if http_key == "request_success":
            numerator, denominator = http_ok, entries
            http_value = http_ratio
        else:
            numerator, denominator = (
                availability["numerator"],
                availability["denominator"],
            )
            http_value = availability["ratio"]
        availability_cell = http_rate_cell(numerator, denominator)
        if availability["denominator"] and http_key == "request_availability":
            availability_cell += (
                f'<small>5xx {availability["failures_5xx"]:,} 条</small>'
            )
        availability_cell += f'<small>SLO ≥ {slo["http_min"]:.2%}</small>'
        observations = {
            http_key: {
                "value": http_value,
                "numerator": numerator,
                "denominator": denominator,
            }
        }
        metrics = {http_key: metric_result(http_value, slo["http_min"])}
        latency_proportions, latency_cells = {}, []
        for metric in ("ttft", "tpot"):
            values = row[f"{metric}_estimate"]
            numerator, denominator = values.get("within_threshold", 0), values.get(
                "denominator", 0
            )
            if not 0 <= numerator <= denominator <= logs.get("stream_requests", 0):
                raise ValueError(f"invalid denominator for {model} {metric}")
            ratio = numerator / denominator if denominator else None
            values["ratio"] = ratio
            latency_proportions[metric] = ratio
            factor = 1000 if metric == "ttft" else 1
            unit = "s" if metric == "ttft" else "ms/token"
            threshold = slo[f"{metric}_ms"]
            if percentile_mode:
                value = values["p95"]
                if (value is None) != (denominator == 0):
                    raise ValueError(f"invalid P95 sample count for {model} {metric}")
                observed = (
                    f"<strong>{value / factor:.2f} {unit}</strong>"
                    if value is not None
                    else "—"
                )
                cell = f"{observed}<small>{denominator:,} 个有效请求</small>"
                target = f"SLO ≤ {threshold / factor:g} {unit}"
                metrics[metric] = metric_result(value, threshold, maximum=True)
            else:
                cell = estimate(values)
                value = ratio
                minimum = slo[f"{metric}_min"]
                target = f"SLO ≥ {minimum:.2%}（≤ {threshold / factor:g} {unit}）"
                metrics[metric] = metric_result(ratio, minimum)
            observations[metric] = {
                "value": value,
                "unit": ("ms" if metric == "ttft" else "ms/token")
                if percentile_mode
                else "ratio",
                "aggregation": "p95" if percentile_mode else "attainment",
                "denominator": denominator,
            }
            if not percentile_mode:
                observations[metric]["numerator"] = numerator
            latency_cells.append(
                f"<td>{cell}<small>{target}</small>{metric_badge(metrics[metric])}</td>"
            )
        overall = overall_result(metrics)
        row["sla"] = {
            "metrics": metrics,
            "status": overall,
        }
        if http_key == "request_availability":
            row["sla"]["request_availability_target"] = slo["http_min"]
        if not percentile_mode:
            row["sla"].update(
                {
                    "ttft_target_proportion": slo["ttft_min"],
                    "ttft_threshold_ms": slo["ttft_ms"],
                    "tpot_target_proportion": slo["tpot_min"],
                    "tpot_threshold_ms_per_token": slo["tpot_ms"],
                    "ttft_proportion": latency_proportions["ttft"],
                    "tpot_proportion": latency_proportions["tpot"],
                }
            )
        row["http_2xx"] = {
            "numerator": http_ok,
            "denominator": entries,
            "ratio": http_ratio,
        }
        row["request_availability"] = availability
        if "slo" in row:
            row["sli"] = observations
        rows.append(
            f"""<tr>
    <th scope="row">{model}</th>
    <td id="{http_sli_anchor(business_id, scene_id, row["model"])}">{availability_cell}{metric_badge(metrics[http_key])}</td>
    {"".join(latency_cells)}
    </tr>"""
        )
        strict = row["strict_timing_fields"]
        audit.append(
            f"""<tr><th scope="row">{audit_model}</th>
    <td>{entries:,}</td><td>{count(logs, "unique_unambiguous_requests")}</td>
    <td>{count(logs, "stream_requests")}</td><td>{count(logs, "non_stream_requests")}</td>
    <td>{count(logs, "unknown_response_type")}</td>
    <td>{count(logs, "duplicate_request_id_entries")}</td>
    <td>{count(logs, "missing_request_id")} / {count(logs, "conflicting_request_id")}</td>
    <td>{count(strict, "first_valid")} / {count(strict, "last_valid")} / {count(strict, "explicit_terminal_field")}</td>
    <td>{count(row["ttft_estimate"], "unmeasurable")} / {count(row["tpot_estimate"], "unmeasurable")}</td>
    </tr>"""
        )
    http_heading = "请求成功率" if http_key == "request_success" else "请求可用率"
    latency_heading = "P95" if kind == "percentile" else "达成率"
    table = f"""<div class="table"><table>
      <thead><tr><th scope="col">模型</th><th scope="col">{http_heading}</th>
      <th scope="col">流式请求 TTFT {latency_heading}</th>
      <th scope="col">流式请求 TPOT {latency_heading}</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table></div>"""
    return table, "".join(audit)


def render(data, insights=""):
    """Render and verify one standalone HTML report."""
    if data.get("gateway_key_exclusion_applied") and "businesses" not in data:
        raise ValueError("历史日报取数口径不一致")
    sections, audit, diagnostics = [], [], []
    policy_date = data.get("scenario_effective_from", data["business_date"])
    _, policy = scenario_config(date.fromisoformat(policy_date))
    availability_targets = {
        (business["id"], scene["id"]): scene["availability_slo"]
        for business in policy
        for scene in business["scenes"]
        if "availability_slo" in scene
    }
    groups = list(report_groups(data))
    for business_id, name, scene in groups:
        label = f'{name} · {scene["name"]}' if business_id else ""
        table, audit_rows = render_group(
            scene["rows"],
            scene["kind"],
            label,
            business_id,
            scene["id"],
            http_sli_key(scene),
        )
        if label:
            description = escape(scene["description"])
            target = availability_targets.get((business_id, scene["id"]))
            sections.append(
                f"<section><h3>{escape(label)}</h3>"
                f'<p class="scene-description">{description}</p>'
                f"{render_scene_availability(scene, target)}{table}</section>"
            )
        else:
            sections.append(table)
        audit.append(audit_rows)
        diagnostics.extend(
            {**row, "model": f'{label} · {row["model"]}' if label else row["model"]}
            for row in scene["rows"]
        )
    payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).replace(
        "<", "\\u003c"
    )
    template = Template(
        Path(__file__).with_name("report-template.html").read_text(encoding="utf-8")
    )
    start, end = (
        datetime.fromisoformat(data[key]).astimezone(SHANGHAI)
        for key in ("start", "end")
    )
    html = template.substitute(
        title="模型服务 SLA 日报" if "businesses" in data else "实验室科研模型服务",
        window_start=start.strftime("%Y-%m-%d %H:%M"),
        window_end=end.strftime("%Y-%m-%d %H:%M"),
        model_sections="".join(sections),
        scenario_method=(
            "<li>共享模型路由先按专用网关凭据归属，剩余流量按路由归属。</li>"
            "<li>场景整体请求可用率为各模型 HTTP 2xx、3xx 条目之和除以 2xx、3xx、5xx 条目之和。流式 TTFT、TPOT 的 P95 按各自有效样本的最近秩计算。</li>"
            + (
                "<li>模型请求成功率以全部匹配条目为分母。</li>"
                if any(
                    http_sli_key(scene) == "request_success" for _, _, scene in groups
                )
                else ""
            )
            if "businesses" in data
            else "<li>匹配七个模型路由的请求均计入，包括匹配的 zero2x 请求。</li>"
        ),
        rate_limits=rate_limit_rows(diagnostics),
        audit="".join(audit),
        insights=insights,
        payload=payload,
    )
    parser = InlineReportParser()
    parser.feed(html)
    if (
        json.loads("".join(parser.inline)) != data
        or parser.external_assets
        or not diagnostics
    ):
        raise ValueError("invalid standalone report")
    return html


def scene_availability(scene):
    totals = Counter()
    for row in scene["rows"]:
        totals.update(row["http_status"])
    return request_availability(totals)


def render_scene_availability(scene, target=None):
    metric = scene_availability(scene)
    if target is None and scene["kind"] == "attainment":
        targets = {row["slo"]["http_min"] for row in scene["rows"]}
        if len(targets) == 1:
            target = targets.pop()
    slo = f"≥ {target:.2%}" if target is not None else "未设定"
    status = (
        metric_result(metric["ratio"], target)["status"]
        if target is not None
        else UNDETERMINED
    )
    ratio = metric["ratio"]
    observed = f"{ratio:.2%}" if ratio is not None else "—"
    requests = (
        f'{metric["numerator"]:,} / {metric["denominator"]:,} 条'
        if ratio is not None
        else "无记录"
    )
    return f"""<dl class="scene-availability" aria-label="场景整体请求可用率汇总">
      <div><dt>整体请求可用率</dt><dd><strong>{observed}</strong>
        <small>可用率 SLO {slo}</small><small>{requests}</small></dd></div>
      <div><dt>5xx 总数</dt><dd>{metric["failures_5xx"]:,} 条</dd></div>
      <div><dt>达标状态</dt><dd>{status_badge(status)}</dd></div>
    </dl>"""


class InlineReportParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.inline = []
        self.external_assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("id") == "report-data":
            self.reading = True
        if set(attrs).intersection({"src", "href"}):
            self.external_assets.append(attrs)

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False

    def handle_data(self, content):
        if self.reading:
            self.inline.append(content)


def main():
    """Collect the previous Shanghai business day unless a date is supplied."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date", type=date.fromisoformat, help="business date as YYYY-MM-DD"
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path(__file__).resolve().parent
    )
    args = parser.parse_args()
    today = datetime.now(SHANGHAI).date()
    day = args.date or today - timedelta(days=1)
    if day >= today:
        parser.error("select a completed business day")

    grafana_url = os.environ.get("GRAFANA_URL", GRAFANA_URL).rstrip("/")
    base_url = f"{grafana_url}/api/datasources/proxy/uid/{LOKI_UID}"
    data = collect(day, base_url)
    html = render(data)
    output_dir = args.output_dir / day.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "index.html"
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=output_dir, delete=False
    ) as file:
        temp = Path(file.name)
        try:
            file.write(html)
            file.flush()
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)
    print(f"{day}: wrote {output} using {data['loki_pages']} Loki pages", flush=True)


if __name__ == "__main__":
    main()
