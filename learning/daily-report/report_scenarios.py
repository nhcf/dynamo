"""Business-day versions of the SLA scopes and objectives."""

import json
import re
from datetime import date
from pathlib import Path

MODELS = {
    "litellm-service-021sfm-236b-thinking": "021SFM-236B-Thinking",
    "litellm-service-021sfm-236b-instruct": "021SFM-236B-Instruct",
    "litellm-service-deepseek-v4-flash": "DeepSeek-V4-Flash-0731",
    "litellm-service-deepseek-v4-1-flash": "DeepSeek-V4.1-Flash-1017",
    "litellm-service-glm-5-3": "GLM-5.3",
    "litellm-service-kimi-k3": "Kimi-K3",
    "021-guarantee-litellm-service-021sfm-32b-thinking": "021SFM-32B-Thinking",
}

LAB_SLO = {
    "http_min": 0.995,
    "ttft_min": 0.95,
    "tpot_min": 0.95,
    "ttft_ms": 5000,
    "tpot_ms": 50,
}
ZERO2X_SLO = {"http_min": 0.99, "percentile": 95, "ttft_ms": 10000, "tpot_ms": 50}
VERSIONS = {
    date(2026, 11, 30): (
        {
            "id": "zero2x",
            "name": "zero2x",
            "scenes": (
                {
                    "id": "routine",
                    "name": "日常维护",
                    "description": "在线推理的基础保障",
                    "kind": "percentile",
                    "slo": ZERO2X_SLO,
                    "availability_slo": 0.995,
                    "models": (
                        ("litellm-service-021sfm-236b-thinking", "zero2x", {}),
                        ("021-guarantee-litellm-service-021sfm-32b-thinking", None, {}),
                    ),
                },
            ),
        },
        {
            "id": "lab",
            "name": "实验室科研模型服务",
            "scenes": (
                {
                    "id": "routine",
                    "name": "日常维护",
                    "description": "科研模型在线推理",
                    "kind": "attainment",
                    "slo": LAB_SLO,
                    "models": (
                        ("litellm-service-021sfm-236b-thinking", None, {}),
                        ("litellm-service-021sfm-236b-instruct", None, {}),
                        ("litellm-service-deepseek-v4-flash", None, {}),
                        ("litellm-service-deepseek-v4-1-flash", None, {}),
                        ("litellm-service-glm-5-3", None, {}),
                        ("litellm-service-kimi-k3", None, {"tpot_ms": 200}),
                    ),
                },
            ),
        },
    ),
}

# The HTTP objective is independent of how the scene measures streaming latency.
VERSIONS[date(2026, 12, 7)] = tuple(
    {
        **business,
        "scenes": tuple(
            {
                **scene,
                "http_metric": "request_availability",
                "slo": {**scene["slo"], "http_min": scene["availability_slo"]},
            }
            for scene in business["scenes"]
        ),
    }
    if business["id"] == "zero2x"
    else business
    for business in VERSIONS[date(2026, 11, 30)]
)


def scenario_config(day):
    effective = max((start for start in VERSIONS if start <= day), default=None)
    return (effective, VERSIONS[effective]) if effective else (None, ())


def credential_values(references):
    path = Path.home() / ".config/dynamo-sla/gateway-keys.json"
    if not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("配置业务凭据时需要仅当前用户可读的 gateway-keys.json")
    values = json.loads(path.read_text(encoding="utf-8"))
    credentials = {ref: values.get(ref, "") for ref in references}
    if any(
        not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.~+/=-]+", value)
        for value in credentials.values()
    ):
        raise ValueError("业务凭据有缺失或格式无效")
    if len(set(credentials.values())) != len(credentials):
        raise ValueError("多个业务凭据引用使用了相同的值")
    return credentials
