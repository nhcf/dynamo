# 故障后：全链路 Trace（网关）

- **状态**：待命
- **会话名**：`故障后: 全链路trace(网关)`
- **Session ID**：`01a1ce4d-dfa4-7450-942c-fa4ce0f97a1e`
- **最后更新时间**：2026-12-04T10:39:05+08:00（北京时间）

## 职责与原表行号

陈昕主办第 **9 行**。维护 Higress → LiteLLM → Dynamo 的跨集群 Trace 查询，从网关 Request ID 定位端到端 Trace。第 9 行的具体交付是留存 **2026-12-03 DeepSeek-V4.1-Flash-1017 的一条 504 可回放样本**，记录 Request ID、Trace ID、查询时间窗和复查步骤，交给 MTL 会话验证。会话 ID 与任务映射一致，原表为空，行号沿用总控任务映射。 [任务映射](../../task-map.md) · [任务原表](../../../sla-driver-issues.md)

## 当前工作与最近结果

当前没有新的派工。历史生产请求已验证跨集群 Trace 可查询，12 月 3 日目标模型的 504 回放样本仍待提取。 [同日 5xx 问题分析](../../../../daily-report/cases/2026-12-03-5xx.md)

- **链路验证**。maas-dev 对生产同款 LiteLLM v1.85.0 和官方 v1.111.1 做了出站对照。开启原生转发可保留入站 Trace ID。12 月 3 日核对 maas-prod 的 9 个 LiteLLM 副本已更新，生产样本的 Higress、LiteLLM、v5000 Dynamo frontend 和 worker 已共用 Trace ID。原生转发后的 LiteLLM 入口和 Dynamo 入口同挂在 Higress 出站 Span 下。 [接入说明](../../../../full-otel-trace/maas-prod/integration/otel-trace-integration.md) · [生产链路样本](http://isg.fed.zhejianglab.org/grafana/d/maas-prod-otel-traces/maas-prod-7c-otel-trace-explorer?var-cluster_id=maas-prod&var-trace_id=ef8cb5e776d59f0eb863c4bc1ba0ae4e&from=1796280060000&to=1796280780000)
- **Request ID 映射**。生产 Grafana 已按同一条真实请求验证双向查询。历史样本的 Trace ID 为 `ef8cb5e776d59f0eb863c4bc1ba0ae4e`，Higress Request ID 为 `b735fd88-343d-9dc6-ac6f-9889ff146ff5`，查询窗口为 12 月 3 日 14:41–14:53。该样本用于验证映射，目标 504 的状态仍待核验。 [线上映射结果](http://isg.fed.zhejianglab.org/grafana/d/maas-prod-otel-traces/maas-prod-7c-otel-trace-explorer?var-cluster_id=maas-prod&var-request_id=b735fd88-343d-9dc6-ac6f-9889ff146ff5&var-trace_id=ef8cb5e776d59f0eb863c4bc1ba0ae4e&from=1796280060000&to=1796280780000) · [本地看板 JSON](../../../../full-otel-trace/maas-prod/grafana/grafana-otel-traces.json)
- **看板超时**。线上 Trace 搜索面板已切到独立数据源，查询超时调为 10 秒。发布时验证了耗时 2.01 秒的查询和上述 Request ID 映射。Waterfall 与 Call Map 仍绑定原数据源，10 秒设置目前以线上为准。 [生产运维文档及排查入口](../../../../full-otel-trace/maas-prod/clickhouse-kafka/kafka-clickhouse-production-runbook.md) · [全链路 Trace 项目入口](../../../../full-otel-trace/README.md)

## 下一步与所需反馈

- 接到第 9 行派工后，从 [12 月 3 日 5xx 问题分析](../../../../daily-report/cases/2026-12-03-5xx.md)和关联的 [#1221 网关响应超时](https://github.com/nhcf/NanHuInfer/issues/1221) 确定故障时间段。在生产 Higress 日志按 `DeepSeek-V4.1-Flash-1017`、HTTP 504 和 `UT` 找到一个请求，用 Request ID 在 Grafana 反查 Trace ID，记录带时区的查询窗口、Span 覆盖和复查步骤。
- 取得样本后交给 MTL 会话负责人。请对方用同一 Request ID、Trace ID 和时间窗补核后端的排队、首包或响应异常证据，并反馈可确认的故障发生段和证据链接。若目标请求缺少下游 Span，记录已查到的最末一跳并请 v5000 值班同事补查同请求的后端日志。

此后每次完成总控派发任务或状态实质变化时更新本文件。无新任务时保留最近结果，状态记为「待命」。
