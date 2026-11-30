# 开发机 1

| 任务 | 入口 | 执行范围 |
| --- | --- | --- |
| maas-prod Trace | [生产环境索引](../../full-otel-trace/maas-prod/README.md)及[入库手册](../../full-otel-trace/maas-prod/clickhouse-kafka/kafka-clickhouse-production-runbook.md) | 接入核对、Collector、Kafka 与 ClickHouse。上线、A/B 切换和回退属于生产变更。 |
| maas-dev Trace | [测试环境索引](../../full-otel-trace/maas-dev/README.md)及[历史平台审计](../../maas-dev-deployment/index.html) | 查既有验证记录。需要更新 Kubernetes 快照时用 [collect.py](../../maas-dev-deployment/collect.py) 在线只读采集，该脚本会写入本地快照。仅重建审计页面时用 [render.py](../../maas-dev-deployment/render.py)。 |
| SLA 日报与周报 | [SLA 日报技能](../../../.agents/skills/sla-daily-report/SKILL.md)及[指标口径](../../daily-report/report.md) | 读取已有报表可离线完成。[run_report.py](../../daily-report/run_report.py) 查询在线数据源并生成本地 HTML。发布走技能中的报表平台流程。 |
| SLA 5xx 初查 | [5xx 调查技能](../../../.agents/skills/sla-5xx-case/SKILL.md)及[现有案例](../../daily-report/cases/) | 核对网关与日报数据。ACK 或 v5000 的后端证据从[开发机 2](../dev-machine-2/README.md)补查。 |

返回[开发机索引](../README.md)。
