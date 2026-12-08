"""Summarize model impact and day-over-day changes from report counters."""

from html import escape

from run_report import FAILED, http_sli_key, report_groups, request_availability

METRICS = {
    "request_availability": ("请求可用率", None),
    "ttft_estimate": ("TTFT 达成率", "ttft_threshold_ms"),
    "tpot_estimate": ("TPOT 达成率", "tpot_threshold_ms_per_token"),
}


def insight_model_name(row):
    model = escape(row["model"])
    if row["sla"]["status"] == FAILED:
        return f'<strong class="insight-model-fail">{model}</strong>'
    return model


def http_impact(rows):
    failures = [row["request_availability"]["failures_5xx"] for row in rows]
    total = sum(failures)
    if not total:
        return (
            "当天无 5xx 日志条目。"
            if any(row["logs"].get("entries") for row in rows)
            else "当天无匹配网关日志。"
        )
    index = max(range(len(rows)), key=failures.__getitem__)
    row = rows[index]
    codes = {
        code: count
        for code, count in row["http_status"].items()
        if len(code) == 3 and code.startswith("5")
    }
    code = max(codes, key=codes.__getitem__)
    return (
        f"{insight_model_name(row)} 有 {failures[index]:,} 条 5xx，占全部模型 5xx "
        f"{failures[index] / total:.1%}。最常见的 5xx 状态码为 {escape(code)}（{codes[code]:,} 条）。"
    )


def latency_impact(rows, key):
    metrics = [(row, row[key]) for row in rows]
    amounts = [
        (
            row,
            values.get("denominator", 0) - values.get("within_threshold", 0),
            values.get("denominator", 0),
        )
        for row, values in metrics
    ]
    total = sum(missed for _, missed, _ in amounts)
    if not total:
        return "无超阈值样本" if any(samples for _, _, samples in amounts) else "无有效样本"
    row, missed, samples = max(amounts, key=lambda item: item[1])
    return f"{insight_model_name(row)} {missed:,} / {samples:,} 个超阈值，占全部超阈值样本 {missed / total:.1%}"


def daily_change(rows, previous, kind, http_key):
    if previous is None:
        return "缺少前一日的日报数据。"
    by_model = {row["model"]: row for row in previous["rows"]}
    changes = []
    latency_changes = {"ttft_estimate": [], "tpot_estimate": []}
    metrics = METRICS
    if kind == "percentile":
        metrics = (
            {"http_2xx": ("请求成功率", None)}
            if http_key == "request_success"
            else {"request_availability": METRICS["request_availability"]}
        )
    for row in rows:
        prior = by_model.get(row["model"])
        if (
            not prior
            or prior["route"] != row["route"]
            or prior.get("traffic") != row.get("traffic")
        ):
            continue
        if (
            kind == "percentile"
            and prior["slo"]["percentile"] == row["slo"]["percentile"]
        ):
            for key in latency_changes:
                old, new = prior[key]["p95"], row[key]["p95"]
                if old is not None and new is not None:
                    latency_changes[key].append((new - old, row, old, new))
        for key, (label, threshold) in metrics.items():
            if threshold and prior["sla"][threshold] != row["sla"][threshold]:
                continue
            old_values = (
                request_availability(prior["http_status"])
                if key == "request_availability"
                else prior[key]
            )
            new_values = row[key]
            old, new = old_values["ratio"], new_values["ratio"]
            if old is None or new is None:
                continue
            changes.append(
                (
                    new - old,
                    row,
                    label,
                    old,
                    new,
                    key,
                    old_values["denominator"],
                    new_values["denominator"],
                )
            )
    summaries = []
    if changes:
        change, row, label, old, new, key, old_count, new_count = max(
            changes, key=lambda item: abs(item[0])
        )
        unit = "条" if key in {"request_availability", "http_2xx"} else "个"
        summaries.append(
            f'{insight_model_name(row)} 的{label}从 {escape(previous["business_date"])} 的 {old:.2%} 变为 {new:.2%}'
            f"（{change * 100:+.2f} 个百分点）。分母从 {old_count:,} {unit}变为 {new_count:,} {unit}。"
        )
    for key, label, factor, unit in (
        ("ttft_estimate", "TTFT", 1000, "s"),
        ("tpot_estimate", "TPOT", 1, "ms/token"),
    ):
        if latency_changes[key]:
            change, row, old, new = max(
                latency_changes[key], key=lambda item: abs(item[0])
            )
            quantile = row["slo"]["percentile"]
            summaries.append(
                f"{insight_model_name(row)} 的 {label} P{quantile} 从 {old / factor:.2f} "
                f"变为 {new / factor:.2f} {unit}（{change / factor:+.2f} {unit}）。"
            )
    return "".join(summaries) or "与前一日无可比的指标样本。"


def render_insights(data, previous):
    """Render three observations without modifying the SLA data."""
    previous_groups = (
        {
            (business, scene["id"]): scene
            for business, _, scene in report_groups(previous)
        }
        if previous
        else {}
    )
    sections = []
    for business, name, scene in report_groups(data):
        rows = scene["rows"]
        old_scene = previous_groups.get((business, scene["id"]))
        comparable = (
            {"business_date": previous["business_date"], "rows": old_scene["rows"]}
            if old_scene and old_scene["kind"] == scene["kind"]
            else None
        )
        change = daily_change(rows, comparable, scene["kind"], http_sli_key(scene))
        if previous and comparable is None:
            change = "前一日报未提供同口径的业务场景数据。"
        title = f'<h3>{escape(name)} · {escape(scene["name"])}</h3>' if business else ""
        sections.append(
            f"""{title}<ul>
    <li><strong>5xx 影响最大</strong>。{http_impact(rows)}</li>
    <li><strong>延迟超阈值贡献最大</strong>。TTFT 为 {latency_impact(rows, "ttft_estimate")}。TPOT 为 {latency_impact(rows, "tpot_estimate")}。</li>
    <li><strong>较前一日变化最大</strong>。{change}</li>
  </ul>"""
        )
    return f"""<section class="notes" aria-labelledby="report-insights">
  <h2 id="report-insights">数据洞察</h2>
  {"".join(sections)}
</section>"""
