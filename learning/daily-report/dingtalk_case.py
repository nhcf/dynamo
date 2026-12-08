"""Send a published SLA case to the configured DingTalk group robots."""

import base64
import hashlib
import hmac
import json
import re
import time
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from publish_daily_report import STATE, save_receipt
from run_report import report_groups, scene_availability

CONFIG = Path.home() / ".config/dynamo-sla/dingtalk-case.json"


def message(day, markdown, report_url, comment_url, data):
    title = f"{day} SLA 每日问题"
    lines = [f"### {title}"]
    for _, business, scene in report_groups(data):
        metric = scene_availability(scene)
        ratio = metric["ratio"]
        value = "无有效样本" if ratio is None else f"{ratio:.2%}"
        lines.append(
            f'{business} · {scene["name"]} 整体请求可用率 **{value}**'
            f'（{metric["numerator"]:,} / {metric["denominator"]:,} 条有效请求，'
            f'5xx {metric["failures_5xx"]:,} 条）。'
        )
    issue_base = "https://github.com/nhcf/NanHuInfer/issues/"
    references = re.compile(
        r"https://github\.com/nhcf/NanHuInfer/issues/(\d+)|(?<![\w/])#(\d+)"
    )
    shown = set()
    for raw in markdown.splitlines():
        line = raw.strip()
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) == 3 and cells[1] and cells[1][0].isdigit():
                linked = re.sub(
                    r"\[[^\]]*\]\([^)]+\)|(?<![\w/])#(\d+)",
                    lambda m: f"[#{m[1]}]({issue_base}{m[1]})" if m[1] else m[0],
                    cells[2],
                )
                lines.append(f"- **{cells[1]}**　{cells[0]}（{linked}）")
                shown.update(a or b for a, b in references.findall(line))
    extra = dict.fromkeys(a or b for a, b in references.findall(markdown))
    extra_links = [
        f"[#{n}]({issue_base}{n})" for n in extra if n not in shown and n != "1206"
    ]
    if extra_links:
        lines.append("评论补充关联：" + "、".join(extra_links))
    lines.append(f"[预发问题报表]({report_url}) · [当日跟踪评论]({comment_url})")
    return {
        "msgtype": "markdown",
        "markdown": {"title": title, "text": "\n\n".join(lines)},
    }


def send_case(day, markdown, report_url, comment_url, data):
    if not CONFIG.exists():
        return
    if CONFIG.stat().st_mode & 0o077:
        raise ValueError("钉钉配置文件权限应为 0600")
    config = json.loads(CONFIG.read_text())
    robots = config.get("robots", [config])
    body = json.dumps(
        message(day, markdown, report_url, comment_url, data), ensure_ascii=False
    ).encode()
    errors = []
    for index, robot in enumerate(robots, start=1):
        try:
            send_to_robot(day, robot, body, comment_url)
        except (ValueError, KeyError, OSError, RuntimeError, HTTPException) as exc:
            errors.append(
                f"群 {index}：{exc}"
                if isinstance(exc, RuntimeError)
                else f"群 {index}：{type(exc).__name__}"
            )
    if errors:
        raise RuntimeError("；".join(errors))


def send_to_robot(day, config, body, comment_url):
    url = urlsplit(config["webhook"])
    query = parse_qs(url.query)
    if (url.scheme, url.netloc, url.path) != (
        "https",
        "oapi.dingtalk.com",
        "/robot/send",
    ) or not query.get("access_token"):
        raise ValueError("钉钉群机器人 Webhook 格式无效")
    params = {"access_token": query["access_token"][0]}
    if config.get("secret"):
        secret = config["secret"]
        stamp = str(time.time_ns() // 1_000_000)
        mac = hmac.digest(secret.encode(), f"{stamp}\n{secret}".encode(), "sha256")
        params.update(timestamp=stamp, sign=base64.b64encode(mac).decode())
    target = hashlib.sha256(params["access_token"].encode()).hexdigest()[:16]
    receipt = STATE / f"cases-{day}.{target}.dingtalk.json"
    try:
        with receipt.open("x") as handle:
            json.dump({"status": "pending", "date": str(day)}, handle)
    except FileExistsError:
        if json.loads(receipt.read_text()).get("status") == "sent":
            return
        raise RuntimeError(f"{day} 钉钉上次发送结果未确认，请核对群消息和回执") from None
    connection = HTTPSConnection(url.hostname, timeout=20)
    try:
        connection.request(
            "POST",
            url.path + "?" + urlencode(params),
            body,
            {"Content-Type": "application/json; charset=utf-8"},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"钉钉返回 HTTP {response.status}，送达结果待核对")
        result = json.loads(response.read())
        if "errcode" not in result:
            raise ValueError("钉钉未返回业务状态码")
        if result["errcode"] != 0:
            receipt.unlink()
            raise RuntimeError(f"钉钉拒绝发送，错误码 {result['errcode']}")
    finally:
        connection.close()
    save_receipt(receipt, {"date": str(day), "status": "sent", "comment": comment_url})
