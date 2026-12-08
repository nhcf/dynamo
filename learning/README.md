# Dynamo 学习与运维资料

源码教程、可观测专题、部署记录和 SLA 报表的统一入口。

## Agent 执行入口

- **在线任务**按目标选择开发机。[开发机 1](environments/dev-machine-1/README.md)处理 `maas-prod`、`maas-dev` 和 SLA 日报数据，[开发机 2](environments/dev-machine-2/README.md)处理 `ack-LB*` 和 `v5000` 后端。访问范围与交接方法见[开发机索引](environments/README.md)。
- **离线任务**直接使用下方的功能索引。阅读现有报表、检查快照和重建教程可以在任一开发机完成。

## 按功能查找

| 专题 | 入口 |
| --- | --- |
| 全链路 Trace | [专题索引](full-otel-trace/README.md)、[Kafka → ClickHouse 入库设计](full-otel-trace/kafka-clickhouse-otel-ingestion-design.md) |
| SLA 工作总控 | [陈昕任务映射与子会话交接](SLA-Manager/sla-operations/task-map.md) |
| SLA 日报 | [指标口径与日报方案](daily-report/report.md)、[日报技能与操作流程](../.agents/skills/sla-daily-report/SKILL.md)、[5xx 案例](daily-report/cases/)、[周报](daily-report/weekly/) |
| Dynamo 可观测 | [Prometheus 指标指南](tutorials/prometheus-metrics-guide.html)、[HiCache 与 Mooncake 指标](tutorials/kvstore-hicache-metrics.html)、[NHI Grafana 看板](nhi-dashboard/README.md)、[Mooncake Master 看板](mooncake/dashboard/README.md) |
| 源码教程 | [00–12 章及专题导航](tutorials/index.html) |
| 模型服务调优 | [Trace Replay 工具与运行指南](dynamo-observation/README.md)、[详细设计 V0.4](dynamo-observation/model-serving-autotuning-design-v0.1.md)、[Issue 提案](dynamo-observation/model-serving-self-improvement-issue-draft.md)、[ACK Replay 调优方案](dynamo-observation/dynamo-replay-optimization-plan.md) |

SLA 日报按日期保存在 `daily-report/YYYY-MM-DD/index.html`。本地[预览首页](index.html)进入完整教程导航。

## 按部署集群查找

在线查询、验证与变更的执行位置见[开发机索引](environments/README.md)。

| 集群 | 资料入口 |
| --- | --- |
| `maas-prod` | [生产 Trace 索引](full-otel-trace/maas-prod/README.md)、[生产入库手册](full-otel-trace/maas-prod/clickhouse-kafka/kafka-clickhouse-production-runbook.md) |
| `maas-dev` | [Trace 验证](full-otel-trace/maas-dev/README.md)、[历史平台审计](maas-dev-deployment/index.html)、[Higress 指标采集](maas-dev-deployment/higress-metrics-collection-plan.md) |
| `ack-LB97i2CZNR` | [部署与 Trace 入口](full-otel-trace/ack-LB97i2CZNR/index.html)、[验收记录](full-otel-trace/ack-LB97i2CZNR/validation/07-verification-report.md)、[Dynamo Grafana 看板](nhi-dashboard/ack-LB97i2CZNR/dashboard/README.md) |
| `v5000` | [后端与指标资料入口](environments/dev-machine-2/README.md) |

## 历史归档

- ACK [Collector 配置快照](full-otel-trace/ack-LB97i2CZNR/collector/archive/)和 [DGD 回退快照](full-otel-trace/ack-LB97i2CZNR/validation/03-dgd-before-patch.json)。
- maas-dev [Collector 指标移除前备份与裁剪脚本](full-otel-trace/maas-dev/collector/archive/)。

## 构建与维护

Use [serve.sh](serve.sh) to preview `learning/` locally.

### Evidence and version boundaries

The original observability, Planner, PD Trace, and index source excerpts are pinned to
`2f296b59274867529ea8deef994e6954520024b6`. All other source chapters use
`9734418e5bc71027e6bd04a09314bf1765208c72`, except the 2026-11-03 Planner
deployment chapter, pinned to `a908c1a14501b4bb03a7c80833edec0f0e571986`.
Compare revisions before combining claims.
Source revisions identify upstream code commits; source links avoid local
documentation-only SHAs. Builders read their pinned Git revision,
independently of the current checkout.
The `*-source-manifest.json` files and `source-manifest.json` retain excerpt paths,
line ranges, revisions, and source hashes; they are part of the documentation.

The user-provided ACK snapshot describes a private SGLang runtime tagged 1.4.1.
It is a separate evidence source from the pinned source analysis and the maas-dev audit.
The ACK YAML fragment is a merge reference, not a complete deployment manifest.
Collector addresses must be confirmed and replaced before use.

### Rebuild

Python 3 and the pinned Git objects are required. No cluster access is needed.

```sh
python3 learning/tutorials/build_tutorial.py
python3 learning/tutorials/build_planner.py
python3 learning/tutorials/build_pd_trace.py
python3 learning/tutorials/build_control_plane.py
python3 learning/tutorials/build_storage_events.py
python3 learning/tutorials/build_reliability.py
python3 learning/tutorials/build_pd_serving.py
python3 learning/tutorials/build_remaining.py
python3 learning/tutorials/build_planner_deployment.py
python3 learning/maas-dev-deployment/render.py
```

The architecture and lifecycle diagram sources are adjacent `.mmd` files; the chapters
also present their architecture as offline HTML, without an external renderer.

The eight remaining-map chapters and their adjacent architecture diagrams are built
by `build_remaining.py`. Its sources are the pinned Git objects; diagram lane definitions
live in the builder. The other `.mmd` diagrams remain directly maintained.

The HTML walkthroughs and source manifests are generated artifacts. Update their
Python builders and regenerate them instead of editing the outputs directly.
The ACK landing page, deployment snapshot, checklist, YAML fragment, span-design page, walkthrough, and collector reference are maintained directly.

### Browser validation

Requires Node.js 22+ and Chrome. Set `CHROME_BIN` if Chrome is not installed at
`/opt/google/chrome/chrome`.

```sh
node learning/tutorials/validate.mjs observability.html
node learning/tutorials/validate.mjs planner.html
node learning/tutorials/validate.mjs pd-trace.html
node learning/tutorials/validate.mjs control-plane.html
node learning/tutorials/validate.mjs storage-events.html
node learning/tutorials/validate.mjs reliability.html
node learning/tutorials/validate.mjs pd-serving.html
node learning/tutorials/validate.mjs planner-deployment.html
for page in system-map frontend runtime router backends kv-cache global-routing validation; do
  node learning/tutorials/validate.mjs "$page.html" || exit 1
done
```

The validator checks rendering, source counts, navigation, interactive controls,
and desktop/mobile widths. It removes its temporary Chrome profile and prints
results to stdout instead of retaining reports or screenshots in the repository.
These checks do not run inference, exercise Kubernetes, or prove deployment readiness.

The maas-dev JSON snapshots are inputs to its report renderer. Keep them with
the report. `collect.py` is a separate, explicit live read-only collection tool;
do not run it as part of an offline documentation rebuild.

### Repository hygiene

Keep published documents, reproducible builders, validators, and required evidence.
Do not commit Python caches, browser profiles, screenshots, generated validation
reports, transient graph coverage diagnostics, or superseded drafts.
Keep unpublished skillpack issue drafts local; they are ignored under `maintenance/`.
