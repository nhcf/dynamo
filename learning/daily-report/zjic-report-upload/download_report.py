#!/usr/bin/env python3
"""通过 ZJIC_ACCESS_KEY / ZJIC_ACCESS_SECRET 签名下载指定报表期次。"""

import argparse
import hashlib
import http.client
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile

from upload_report import (
    MAX_BYTES,
    RejectRedirects,
    credentials,
    emit,
    response_error,
    signature_for,
    validate_origin,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="系统 origin，不带路径或尾部斜杠")
    parser.add_argument("--report-id", required=True, help="报表期次的 rse- 标识")
    parser.add_argument("--output", type=Path, required=True, help="保存为 HTML 或 ZIP")
    parser.add_argument("--expected-sha256", help="与发布回执中的 SHA-256 核对后再保存")
    args = parser.parse_args(argv)
    try:
        origin = validate_origin(args.origin)
        if not re.fullmatch(r"rse-[A-Za-z0-9]{1,60}", args.report_id):
            raise ValueError("reportId 格式错误，应为报表期次的 rse- 标识")
        if args.output.suffix.lower() not in {".html", ".htm", ".zip"}:
            raise ValueError("输出文件须为 HTML、HTM 或 ZIP")
        if args.expected_sha256 and not re.fullmatch(
            r"[A-Fa-f0-9]{64}", args.expected_sha256
        ):
            raise ValueError("预期 SHA-256 须为 64 位十六进制摘要")
        if not args.output.parent.is_dir():
            raise ValueError("输出目录不存在")
        if args.output.exists():
            raise ValueError("输出文件已存在")
        key, secret = credentials()
    except (OSError, ValueError) as error:
        emit({"status": "failed", "message": str(error)})
        return 2

    signature = signature_for({"reportId": args.report_id}, secret)
    sensitive = (key, secret, signature)
    request = urllib.request.Request(
        f"{origin}/apis/control-zjic/reportSquare/reports/{args.report_id}/download",
        headers={"X-API-Key": key, "Authorization": signature},
        method="GET",
    )
    opener = urllib.request.build_opener(RejectRedirects())
    try:
        with opener.open(request, timeout=120) as response:
            status = response.status
            content = response.read(MAX_BYTES + 1)
            content_type = response.headers.get_content_type()
            if status != 200 or content_type.endswith(("/json", "+json")):
                result = response_error(status, content[:65537])
                result.pop("outcomeUnknown")
                emit(result, sensitive)
                return 1
    except urllib.error.HTTPError as error:
        with error:
            try:
                raw = error.read(65537)
            except (OSError, http.client.HTTPException):
                raw = b""
        result = response_error(error.code, raw)
        result.pop("outcomeUnknown")
        emit(result, sensitive)
        return 1
    except (OSError, http.client.HTTPException):
        emit({"status": "failed", "message": "连接、TLS 或响应读取失败"}, sensitive)
        return 1

    try:
        if not content or len(content) > MAX_BYTES:
            raise ValueError("下载内容须非空且不超过 20 MiB")
        digest = hashlib.sha256(content).hexdigest()
        if args.expected_sha256 and digest != args.expected_sha256.lower():
            raise ValueError("下载文件的 SHA-256 与预期不符")
        with NamedTemporaryFile(dir=args.output.parent) as temporary:
            temporary.write(content)
            temporary.flush()
            os.link(temporary.name, args.output)
    except (OSError, ValueError) as error:
        emit(
            {"status": "failed", "httpStatus": status, "message": str(error)}, sensitive
        )
        return 1

    emit(
        {
            "status": "downloaded",
            "httpStatus": status,
            "origin": origin,
            "reportId": args.report_id,
            "output": str(args.output),
            "bytes": len(content),
            "sha256": digest,
        },
        sensitive,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
