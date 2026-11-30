#!/usr/bin/env python3
"""查询可见区块或期次，下载指定报表原件。"""
import argparse
import hashlib
import http.client
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from upload_report import (
    RejectRedirects,
    credentials,
    emit,
    response_error,
    signature_for,
    validate_origin,
)


def identifier(value, prefix):
    if not re.fullmatch(prefix + r"-[a-zA-Z0-9]+", value):
        raise ValueError("标识格式错误，应以 " + prefix + "- 开头")
    return value


def save_original(response, output):
    if response.getheader("Content-Type", "").split(";")[0] not in {
        "application/zip",
        "application/octet-stream",
        "text/html",
    } or not (
        response.getheader("Content-Disposition", "").lower().startswith("attachment;")
    ):
        raise ValueError("响应不是报表附件")
    digest = hashlib.sha256()
    size = 0
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temp:
        path = Path(temp.name)
    try:
        with path.open("wb") as stream:
            for chunk in iter(lambda: response.read(65536), b""):
                stream.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        length = response.getheader("Content-Length")
        if not size or (length is not None and int(length) != size):
            raise ValueError("报表下载不完整")
        os.link(path, output)  # 完整接收后发布，避免覆盖已有文件。
    finally:
        path.unlink(missing_ok=True)
    return {
        "status": "downloaded",
        "path": str(output),
        "bytes": size,
        "sha256": digest.hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://zjic.zhejianglab.com")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("blocks").add_argument("--keyword")
    sub.add_parser("reports").add_argument("--block-id", required=True)
    download = sub.add_parser("download")
    download.add_argument("--report-id", required=True)
    download.add_argument("--output", required=True, type=Path)
    download.add_argument("--auth", choices=("signed", "session"), default="signed")
    args = parser.parse_args()
    sensitive = []
    try:
        base = validate_origin(args.origin) + "/apis/control-zjic/reportSquare"
        headers = {}
        if args.action == "download":
            rid = identifier(args.report_id, "rse")
            url = base + "/reports/" + rid + "/download"
            if args.output.exists():
                raise ValueError("输出文件已存在，请指定新路径")
        elif args.action == "reports":
            url = base + "/blocks/" + identifier(args.block_id, "rsb") + "/reports"
        else:
            url = base + "/blocks"
            if args.keyword:
                url += "?" + urllib.parse.urlencode({"keyword": args.keyword})
        if args.action == "download" and args.auth == "signed":
            key, secret = credentials()
            headers.update(
                {
                    "X-API-Key": key,
                    "Authorization": signature_for({"reportId": rid}, secret),
                }
            )
            sensitive.extend((key, secret, headers["Authorization"]))
        else:
            token = os.environ.get("ZJIC_ACCESS_TOKEN", "")
            if not token.startswith("AT-"):
                raise ValueError("查询或会话下载需要环境变量 ZJIC_ACCESS_TOKEN（AT- 登录令牌）")
            headers["Authorization"] = token
            sensitive.append(token)
        if os.environ.get("ZJIC_PORTAL_ID"):
            headers["X-Portalid"] = os.environ["ZJIC_PORTAL_ID"]
        opener = urllib.request.build_opener(RejectRedirects())
        with opener.open(
            urllib.request.Request(url, headers=headers), timeout=120
        ) as response:
            if args.action == "download":
                result = save_original(response, args.output)
                result["reportId"] = rid
            else:
                body = json.load(response)
                if str(body.get("code")) != "200" or not isinstance(
                    body.get("data"), list
                ):
                    emit(
                        {
                            "status": "failed",
                            "code": body.get("code"),
                            "requestId": body.get("requestId"),
                        },
                        sensitive,
                    )
                    return 1
                fields = (
                    ("id", "name", "reportCount", "latestReport")
                    if args.action == "blocks"
                    else ("id", "reportDate", "period", "revision", "publishedOn")
                )
                result = {
                    "status": "listed",
                    args.action: [
                        {k: row[k] for k in fields if k in row} for row in body["data"]
                    ],
                }
        emit(result, sensitive)
        return 0
    except urllib.error.HTTPError as error:
        result = response_error(error.code, error.read(8192))
        result.pop("outcomeUnknown", None)
        emit(result, sensitive)
    except (OSError, ValueError, http.client.HTTPException) as error:
        emit({"status": "failed", "message": str(error)}, sensitive)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
