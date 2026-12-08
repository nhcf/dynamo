"""Publish yesterday's reconciled 5xx case to staging and the SLA tracking issue."""

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import run_report as sla
from dingtalk_case import send_case
from publish_daily_report import (
    ROOT,
    STATE,
    TARGETS,
    read_report,
    save_receipt,
    upload_environment,
)

BLOCK = "rsb-1322278571127263232"
ORIGIN = TARGETS["pre"][0]
ISSUE = "repos/nhcf/NanHuInfer/issues"
SUMMARY = ROOT.parents[1] / ".agents/skills/sla-5xx-case/scripts/summarize_5xx.py"


def signatures(day, data):
    routes = {}
    for business, _, scene in sla.report_groups(data):
        for row in scene["rows"]:
            routes[row["route"], row["traffic"]["credential"]] = (
                business,
                scene["id"],
                row["model"],
            )
    credentials = sla.credential_values(sorted({ref for _, ref in routes if ref}))
    query = sla.build_query(sorted({r for r, _ in routes}), credentials)
    query = query.replace("{filename=", '{response_code=~"5..",filename=', 1)
    start = (
        int(datetime.combine(day, time(), sla.SHANGHAI).timestamp()) * sla.NANOSECONDS
    )
    base = (
        os.environ.get("GRAFANA_URL", sla.GRAFANA_URL).rstrip("/")
        + "/api/datasources/proxy/uid/"
        + sla.LOKI_UID
    )
    result = Counter()

    def collect(lo, hi):
        try:
            page = sla.fetch_page(base, query, lo, hi - 1)
        except RuntimeError as exc:
            if str(exc) != "Loki HTTP 504" or hi - lo <= sla.HOUR // 24:
                raise
            page = None
        if page is None or len(page) == sla.PAGE_SIZE:
            mid = (lo + hi) // 2
            if mid == lo:
                raise ValueError("Loki 单时间戳超出分页容量")
            collect(lo, mid)
            collect(mid, hi)
            return
        for _, line in page:
            fields = shlex.split(line)
            _, route, code, flag, detail = fields[:5]
            key = routes.get(
                (route, fields[-1] if credentials else None), routes.get((route, None))
            )
            if key:
                result[(*key, code, flag, detail)] += 1

    for offset in range(48):
        lo = start + offset * sla.HOUR // 2
        collect(lo, lo + sla.HOUR // 2)
    return result


def case_body(day, data, daily_url):
    summary = json.loads(subprocess.check_output([sys.executable, SUMMARY, str(day)]))
    groups = signatures(day, data)
    observed = Counter()
    buckets = defaultdict(Counter)
    for (business, scene, model, code, flag, detail), count in groups.items():
        observed[business, scene, model, code] += count
        if business == "lab":
            buckets[code, flag, detail, model if detail == "via_upstream" else ""][
                model
            ] += count
    expected = {
        (m["business_id"], m["scene_id"], m["model"], code): n
        for m in summary["models"]
        for code, n in m["http_5xx"].items()
    }
    if observed != expected:
        raise ValueError("Loki 5xx 与同日 SLA 快照的逐模型状态码不一致")
    lines = []
    for b in summary["business_summaries"]:
        sli = b["http_sli"]
        total = sum(
            n for (biz, _, _, _), n in observed.items() if biz == b["business_id"]
        )
        target = 0.995 if b["business_id"] == "lab" else 0.99
        value = sli["value"]
        rate = (
            "无有效样本"
            if value is None
            else f"{value:.4%}，{'达标' if value >= target else '未达标'}"
        )
        lines.append(
            f'{b["business"]}{sli["label"]} {rate}（目标 ≥{100*target:g}%）。分母 {sli["denominator"]:,} 条，5xx {total:,} 条。'
        )
        if b["business_id"] == "zero2x":
            statuses = Counter()
            for business, _, scene in sla.report_groups(data):
                if business == "zero2x":
                    for row in scene["rows"]:
                        statuses.update(row["http_status"])
            breakdown = "、".join(
                f"网关状态码 {code} 共 {n:,} 条"
                for code, n in sorted(statuses.items())
                if not code.startswith("2")
            )
            if breakdown:
                lines[-1] += breakdown + "。"
    if buckets:
        table = ["| 主要故障现象 | 当日观测 | 关联子 issue |", "|---|---:|---|"]
        for (code, flag, detail, _), counts in sorted(
            buckets.items(), key=lambda item: -sum(item[1].values())
        )[:3]:
            models = "、".join(f"{m} {n:,} 条" for m, n in counts.most_common())
            issue = "待定位"
            if (code, flag, detail) == ("504", "UT", "response_timeout"):
                symptom, issue = (
                    "网关等待上游超时",
                    "[#1221](https://github.com/nhcf/NanHuInfer/issues/1221)",
                )
            elif (
                code == "503"
                and flag == "UC"
                and detail.startswith("upstream_reset_before_response_started")
            ):
                symptom, issue = (
                    "网关收到响应头前断连",
                    "[#1202](https://github.com/nhcf/NanHuInfer/issues/1202)",
                )
            elif detail == "via_upstream":
                symptom = f"上游返回 HTTP {code}，具体原因待定位"
            else:
                symptom = f"网关返回 HTTP {code}，标记 {flag}，原因待定位"
            table.append(
                f"| {symptom}。{models}。 | {sum(counts.values()):,} 条 {code} | {issue} |"
            )
        lines.insert(1, "\n".join(table))
    lines.append(f"[同日 SLA 日报]({daily_url})")
    return "\n\n".join(lines)


def portal(script, args):
    return json.loads(
        subprocess.check_output(
            [
                sys.executable,
                ROOT / "zjic-report-upload" / script,
                "--origin",
                ORIGIN,
                *args,
            ],
            env=upload_environment("pre"),
            text=True,
        )
    )


def publish(day, check, publish_only=False):
    daily = json.loads((STATE / f"{day}.pre.json").read_text())
    data, digest = read_report(ROOT / str(day) / "index.html", str(day))
    if (daily["origin"], daily["blockId"], daily["reportDate"], daily["sha256"]) != (
        *TARGETS["pre"],
        str(day),
        digest,
    ):
        raise ValueError("预发 SLA 日报回执与业务日快照不一致")
    case = ROOT / "cases" / f"{day}-5xx"
    md, html = case.with_suffix(".md"), case.with_suffix(".html")
    receipt = STATE / f"cases-{day}.{BLOCK}.pre.json"
    if check or not md.exists():
        body = case_body(day, data, daily["viewUrl"])
        if check:
            print(body)
            return
        md.write_text(f"# {day} 模型服务 5xx 问题日报\n\n{body}\n")
    if not html.exists():
        with TemporaryDirectory(dir=case.parent) as tmp:
            rendered = Path(tmp) / "index.html"
            subprocess.run(
                [
                    "pandoc",
                    "--standalone",
                    "--metadata",
                    "lang=zh-CN",
                    "--metadata",
                    f"pagetitle={day} 模型服务 5xx 问题日报",
                    str(md),
                    "-o",
                    str(rendered),
                ],
                check=True,
            )
            rendered.replace(html)
    sha = hashlib.sha256(html.read_bytes()).hexdigest()
    if receipt.exists():
        result = json.loads(receipt.read_text())
    else:
        result = portal(
            "upload_report.py",
            ["--block-id", BLOCK, "--report-date", str(day), "--file", str(html)],
        )
        if result.get("status") != "uploaded" or result.get("sha256") != sha:
            raise ValueError("预发上传回执异常")
        save_receipt(receipt, result)
    if (
        result["sha256"],
        result["origin"],
        result["blockId"],
        result["reportDate"],
    ) != (sha, ORIGIN, BLOCK, str(day)):
        raise ValueError("预发问题报表回执与本地文件不一致")
    with TemporaryDirectory() as tmp:
        portal(
            "download_report.py",
            [
                "--report-id",
                result["reportId"],
                "--output",
                tmp + "/case.html",
                "--expected-sha256",
                sha,
            ],
        )
        heading = f"## {day}"
        entries = subprocess.check_output(
            [
                "gh",
                "api",
                "--paginate",
                ISSUE + "/1206/comments?per_page=100",
                "--jq",
                ".[]|@json",
            ],
            text=True,
        )
        matches = [
            c
            for c in map(json.loads, entries.splitlines())
            if c["body"].splitlines()[:1] == [heading]
        ]
        if len(matches) > 1:
            raise ValueError("同日已有多条评论，请核对")
        if matches:
            url = matches[0]["html_url"]
        else:
            body = (
                heading
                + "\n\n"
                + md.read_text().split("\n", 1)[1].strip()
                + f' · [预发问题报表]({result["viewUrl"]})\n'
            )
            path = Path(tmp) / "comment.md"
            path.write_text(body)
            url = subprocess.check_output(
                [
                    "gh",
                    "issue",
                    "comment",
                    "1206",
                    "--repo",
                    "nhcf/NanHuInfer",
                    "--body-file",
                    str(path),
                ],
                text=True,
            ).strip()
            saved = json.loads(
                subprocess.check_output(
                    ["gh", "api", ISSUE + "/comments/" + url.split("issuecomment-")[-1]]
                )
            )
            if saved["body"].rstrip() != body.rstrip():
                raise ValueError("GitHub 评论回读不一致")
        if publish_only:
            save_receipt(
                STATE / f"cases-{day}.notification.json",
                {
                    "day": str(day),
                    "report_url": result["viewUrl"],
                    "comment_url": url,
                    "daily_sha256": digest,
                },
            )
        else:
            send_from_comment(day, result["viewUrl"], url, data)
        print(day, result["viewUrl"], url, flush=True)


def send_from_comment(day, report_url, comment_url, data):
    comment_id = comment_url.rpartition("#issuecomment-")[2]
    if not comment_id.isdecimal():
        raise ValueError("待发送评论链接缺少 GitHub 评论编号")
    comment = json.loads(
        subprocess.check_output(
            ["gh", "api", f"{ISSUE}/comments/{comment_id}"], text=True
        )
    )
    if (
        comment["html_url"] != comment_url
        or comment_url
        != f"https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-{comment_id}"
        or comment["body"].splitlines()[:1] != [f"## {day}"]
    ):
        raise ValueError("GitHub 评论与 #1206 或待发送业务日不一致")
    send_case(day, comment["body"], report_url, comment_url, data)


def notify(day):
    record = json.loads((STATE / f"cases-{day}.notification.json").read_text())
    data, digest = read_report(ROOT / str(day) / "index.html", str(day))
    if record["day"] != str(day) or record["daily_sha256"] != digest:
        raise ValueError("钉钉待发记录与已核验的 SLA 日报不一致")
    send_from_comment(day, record["report_url"], record["comment_url"], data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=datetime.now(sla.SHANGHAI).date() - timedelta(days=1),
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--publish-only", action="store_true", help="发布报表和评论，准备待发群通知")
    mode.add_argument("--notify-only", action="store_true", help="发送已准备的钉钉群通知")
    mode.add_argument("--check", action="store_true", help="核对 Loki 与日报并预览，不发布")
    args = parser.parse_args()
    if args.notify_only:
        notify(args.date)
    else:
        publish(args.date, args.check, args.publish_only)
