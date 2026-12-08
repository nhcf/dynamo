# 故障中：Grafana 监控、报警与群处理

- **状态**　待命
- **会话名**　`故障中: grafana监控-报警-群处理`
- **Session ID**　`01a23627-dbde-79a3-9692-c911f4ac12d2`
- **最后更新时间**　2026-12-08T11:31:10+08:00（北京时间）

## 职责与原表行号

**原表行号待确认。** 总控映射将本会话登记为已认领的监控工作入口，原表当前为空，映射未列出此会话的行号。陈昕在本会话承担业务模型作业的 Grafana 看板维护、作业可用性判定口径核验、线上发布和配置回读。 [任务映射](../../task-map.md) · [任务原表](../../../sla-driver-issues.md)

## 当前工作与最近结果

**12 月 8 日**完成 Dynamo 与 SMG 的 Job 可用性兼容分析。复制看板 v8 的 Level 2 仅识别 SMG/旧 SGL Router。生产 VictoriaMetrics 的 Dynamo Frontend 目前只发现 ACK 上的两个 demo 采集目标，缺少业务 Job 标签，最近 24 小时也未查到 `dynamo_frontend_model_ready` 或 `dynamo_frontend_router_workers`。MySQL 中 3 个 `nhi-public-dynamo` 作业只查到带 Job 标签的引擎 Worker 采集目标，复跑看板表达式均为「无法判定」。建议先建立 Job 与 Frontend 的准确映射，再按架构归一化可用性。Dynamo 优先接入按模型的 readiness，SMG 按同一 Router 的健康和调度资格判断。注册指标只供排查，逐 Job 推理探测用于验证端到端不可用。本次为只读分析，当前待命。 [复制看板](http://isg.fed.zhejianglab.org/grafana/d/eg61zfrw6qkg0f/23ccb9f6-7155-5451-b6fe-0a8c4660351a?orgId=1&refresh=30s) · [Dynamo 指标文档](https://docs.dynamo.nvidia.com/dynamo/dev/reference/observability/metrics-catalog)

**12 月 4 日**完成「实验室公共服务1202」文件夹的线上告警规则只读核查。11:29 核查时，4 条规则均启用、评估正常、未触发。规则每分钟评估一次，异常持续 2 分钟触发，通知定向到 `DingTalk-MaaS健康`。LiteLLM 检查全部目标是否无法抓取，Higress 和 BatchFlow 各以 50% 为阈值，整体规则取 Higress 比例和 LiteLLM 的 0/1 存活标志中的较小值，以 20% 为阈值。本组未配置逐 Job 或端到端告警。规则评估出错按 `OK` 处理，Higress 和 BatchFlow 面板说明中的持续时间仍与实际规则不一致，告警关联指向旧看板。当前无待执行派工，线上规则保持核查时配置。 [Grafana 告警规则](http://isg.fed.zhejianglab.org/grafana/alerting/list) · [目标文件夹](http://isg.fed.zhejianglab.org/grafana/dashboards/f/eg61e4pmddr7kd/a0a81671-d417-5f7a-b252-1e016ca193b1)

**12 月 3 日**在复制看板上移除右上角的 Trace Explorer 和 Logs Dashboard 链接，已回读确认线上版本为 **v8**。 [复制后的线上看板](http://isg.fed.zhejianglab.org/grafana/d/eg61zfrw6qkg0f/23ccb9f6-7155-5451-b6fe-0a8c4660351a?orgId=1&refresh=30s&var-business_id=geogpt&var-model_name=deepseek-r1-0528&var-jobname=All)

此前发布的 Business Service Manager **v38** 提供 Business ID → Model Name → Job Name 三级筛选，Level 2 展示作业可用性，实例层已移除。Level 2 在同一 Router 指标端点匹配采集状态和 Worker 健康指标。至少一个端点可采集且上报健康 Worker 时显示「可用」，所有已发现端点均可采集且均明确上报无健康 Worker 时显示「不可用」，证据不足时显示「无法判定」。发布时在生产数据源验证了 7 种场景并完成配置回读，示例作业显示「可用」。该口径使用 Router 遥测，端到端推理探测尚未接入。 [原线上看板](http://isg.fed.zhejianglab.org/grafana/d/business-service-manager/business-service-manager?orgId=1&refresh=30s) · [判定参考面板](http://isg.fed.zhejianglab.org/grafana/d/maas-gateway-job-health/af481e4e-e3dc-5266-a6a9-d88bd36a1bbd?orgId=1&editPanel=11) · [生产看板模板](/data/home/bage/github/NanHuInsight/llm-inference/llm-trace/grafana/dashboard/prod/business-service-manager.json)

## 下一步与所需反馈

- 请陈昕或总控维护人补齐原表，并确认本会话的对应行号，以及是否另有告警规则或群处置交付。
- 接到新的可用性核验任务时，按指定业务、模型、Job 和时间窗复查 Router 与 Worker 的证据。若派工要求验证端到端完全不可用，请服务负责人提供可定位到该 Job 的推理探测入口及成功判据。

此后每次完成总控派发任务或状态实质变化时更新本文件。无新任务时保留最近结果，状态记为「待命」。
