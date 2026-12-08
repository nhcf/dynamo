# 故障后：MTL（Metrics、Trace 和 Logs）根因定位

- **状态**：待命
- **会话名**：`故障后: MTL(metrics, trace和logs)根因定位`
- **Session ID**：`01a239be-8256-7dc0-aa27-48c1c8288ddb`
- **最后更新时间**：2026-12-04T14:37:10+08:00（北京时间）

## 职责与原表行号

第 **9 行（MTL 验证）**。陈昕接收网关 Trace 会话交付的故障样本，用指标、Trace 和日志交叉核对同一请求，记录故障发生环节、证据链接和复查步骤。会话名和 ID 已与总控映射及本机 Codex 会话 ID 核对。任务原表当前为空，行号和分工沿用总控映射，待原表补齐后复核。 [陈昕任务映射](../../task-map.md) · [任务原表](../../../sla-driver-issues.md)

## 最近完成 · #1221 生产只读取证

以下均为北京时间。12 月 3 日科研 236B Thinking 有一条 504 可沿同一请求核对到 worker。网关 Request ID 为 `d630d85a-c092-9a30-9955-32649ab4f4a2`，Trace ID 为 `2c4857dc223f4f5d258685c28f2a21d6`，Dynamo 内部 ID 为 `0c528c35-3975-4325-843e-3f653dcca419`。 [生产 Trace](http://isg.fed.zhejianglab.org/grafana/d/maas-prod-otel-traces/?var-cluster_id=maas-prod&var-trace_id=2c4857dc223f4f5d258685c28f2a21d6&from=1796279580000&to=1796281500000) · [#1221](https://github.com/nhcf/NanHuInfer/issues/1221)

| 层 | 观测 |
|---|---|
| Higress | Loki 路由 `litellm-service-021sfm-236b-thinking`，14:33:47.086 开始，1,800.009 秒后 504 UT / response_timeout，上游 172.20.1.56:4000。 |
| LiteLLM | 同 Trace，非流式，鉴权 106 ms，router 0.88 ms，litellm_request 1,799.545 秒，错误码 499。 |
| Dynamo | 前端 14:33:47.589 收到请求，选 worker 0.20 ms。输入 117 token，首 token 136.82 ms，输出 76,341 token，平均 token 间隔 23.57 ms。worker handle_payload 持续 1,799.851 秒。 |
| 容器日志 | 在 v5000 的 nhss-job 按 Pod 前缀 ji-infer-165687652440898752 查 meta，再用上面的外部及内部请求 ID 查 data。14:33:47.598 已进入 generate，15:03:47.096 出现 cancellation / cancelled。 |
| 指标 | VictoriaMetrics 数据源 UID `34afaf30-b0a7-4abb-939a-5df0ef66b219`，15:03:47 查询 `max(max_over_time(sglang:num_queue_reqs{model_name="021SFM-236B-Thinking-1030"}[30m]))` 得 1。此值为模型各序列峰值，不是单请求排队时长。 |

对该请求有高可信度结论：后端很快开始生成，长输出耗尽非流式请求约 30 分钟的网关等待时间，随后取消。触发长输出的原因仍未知。同模型另一个 504 的 Request ID 为 `ebf9b3aa-f84f-9319-b18c-f8d9c5aab647`，Trace ID 为 `19f18c34e5220bd474156530edfbd571`，14:03:40.868 开始，网关耗时 1,800.005 秒。

DeepSeek-V4.1-Flash-1017：12 月 3 日 14:27:39.227 开始的请求 `0bdea4af-bb8b-408c-bedd-6d80f7bd5b89` 在 1,800.018 秒后返回 504。Loki 日志记录 Trace ID `d7d1e536db45136c0e7a4f30021da9f3`，该 ID 在同窗生产 Trace 表中未命中。按 14:57:39 前 30 分钟、同一队列指标统计，DeepSeek-V4.1-Flash、DeepSeek-V4.1-Flash-1017-INT8 两组标签峰值分别 57、3，尚无证据确定该请求命中何组。 [12 月 3 日 5xx 分析](../../../../daily-report/cases/2026-12-03-5xx.md)

11 月 30 日 GLM 原单样本 `511001f8-98a6-4784-9f0a-6329cc7a2994` 已在生产 Loki 复核，18:25:43.864 起，1,800.073 秒后 504，Trace ID 字段为 `-`。GLM-5.3 队列指标同窗单序列最大值为 0。原 issue 已记录 .174 两次调用、分别输出 44,733 和 43,372 token。第 15 分钟首次取消及重发的发起方仍待查。 [关联的 TCP keep-alive 调查](https://github.com/nhcf/NanHuInfer/issues/1219)

## #1200 · 生产请求 ID 复查

北京时间 2026-11-25 11:50:30–11:53:00，使用网关 ID `c344ed5e-fb60-446a-aeb5-c599eee32a3f` 在 ClickHouse 回查。集群 `v5000_prod_ack01`、命名空间 `nhss-job`，Router Pod `ji-infer-165365135625442944-0-router-rs669` 于 11:51:34.604 和 11:51:42.492 同行记录网关 ID、HTTP Span ID `3bd3ce3d-b20c-4685-bd51-a85e42a7466b` 和 Dynamo ID `5120d463-f034-4f84-87ba-8bdd7f1a4be9`。Worker Pod `ji-infer-165365135625442944-0-worker-0-worker-csmjw` 也记录了 Dynamo ID，确认它是传到 Worker 的标识。Worker 窗口共 348 行，Dynamo ID 和候选 `req[d973260f]` 各命中两行，同行命中为 0，`Submitted SGLang Request ID` 为 0。候选的 `cached=0` 仍无法归到目标请求。生产 Trace 同窗无记录，Loki 按模型路由和 ID 未返回日志。 [#1200](https://github.com/nhcf/NanHuInfer/issues/1200)

v1.7.0 标签中 Prefill DEBUG 日志已同时打印 SGLang `rid` 和 Dynamo Context ID，并把该 `rid` 传给引擎。建议后续在预发用两条等长并发请求按 ID 验证映射和 Prefill 实际复用 token 数。生产查询为只读。 [v1.7.0 Prefill 实现](https://github.com/ai-dynamo/dynamo/blob/v1.7.0/components/src/dynamo/sglang/request_handlers/llm/prefill_handler.py#L110-L117)

已在 #1200 发布 v1.7.0 的映射采集、缓存复用和并发验收方案，GitHub 回读核验通过。 [方案评论](https://github.com/nhcf/NanHuInfer/issues/1200#issuecomment-7403647106)

## 既往排查

此前核对了 `jb-aionlineinferenceservice-165693297914829696` 在北京时间 **2026-12-02 14:00–15:00** 的 ClickHouse 容器日志排查，查询结论记录于本文件。

- 在 `nhi_log.log_meta_distributed` 通过 `dros.zjlab.io/jobname` 标签及其关联 Pod 名定位到集群 `v5000_prod_ack01`、命名空间 `nhss-job` 下的 **14 个 Pod、16 个日志序列**。按序列 ID 查 `nhi_log.log_data_distributed`，窗口包含 14:00、截至 15:00 前，共 **0 条日志**。
- 当天最早的关联日志出现在 **16:51:06.821**，来自 `image-pre-pull`，`runner` 的首条日志出现在 **16:51:10.236**。该查询只能确认目标窗口内未查到关联容器日志，根因和服务是否报错均未核实。
- 同日已有业务层汇总可供查阅。 [12 月 2 日 SLA 日报](../../../../daily-report/2026-12-02/index.html) · [12 月 2 日 5xx 分析](../../../../daily-report/cases/2026-12-02-5xx.md)

## 下一步与所需反馈

本轮已完成，待命。如续查，请 LiteLLM 值班提供上述 DeepSeek 请求 ID 对应的 SpendLog、实际推理地址及内部请求 ID，请 v5000 值班按这些字段补 worker 日志。如追查 GLM 重发，请转发链路负责人提供 11 月 30 日 18:40:46 前后两侧出站 POST 和关闭连接的日志。

此后每次完成总控派发任务或状态有实质变化时更新本文件。
