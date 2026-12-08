# 陈昕任务与会话映射

初始化日期为 2026-12-04，时间均为北京时间。[任务原表](../sla-driver-issues.md)当前为 0 字节。以下行号与归属采用陈昕提供的说明，待有内容的原表复核。按初始化时提供的说明，第 8、10 行原为共同负责；2026-12-04 陈昕确认这两项目前均由陈昕负责。第 7、11、12、13 行由其他同事负责，出现实际交付阻塞时才登记对接人和所需输入。

## 已核对的个人会话

会话名来自本机 Codex 索引，ID 已与本地会话记录核对。更新时间取索引更新时间和最近可读助手消息时间中的较晚值。产出摘要来自会话回报，线上指标恢复需另行验证。

| 索引中的会话名 | Session ID | 最近更新 | 用途 | 已有产出或回报 |
|---|---|---|---|---|
| [故障后: 分业务模型服务水位分析](tasks/model-service-utilization/status.md) | 01a1c35a-8a24-70a1-81ff-e113503e7aee | 12-03 19:11 | 第 4、5 行按需支持 | 两个脱敏水位看板，提交 9aa26568d |
| [故障后: 全链路trace(网关)](tasks/gateway-tracing/status.md) | 01a1ce4d-dfa4-7450-942c-fa4ce0f97a1e | 12-03 19:08 | 第 9 行主办 | Trace 搜索成功返回 Higress Request ID b735fd88-343d-9dc6-ac6f-9889ff146ff5 |
| [故障后: 每日SLA日报和周报](tasks/sla-reports/status.md) | 01a1ed5d-dd98-72b2-9fbc-018cec879545 | 12-03 10:20 | 第 4、5 行主办，第 6 行盘点 | 12 月 1 日两份预发日报回下载校验通过 |
| 总任务：以每日 SLA 驱动线上推理服务问题发现、定位与改善 | 01a1f284-fe21-7440-90e6-1a43ed53fe12 | 12-04 10:20 | 个人总控 | 本文件，记录派工和验收 |
| [故障后: 每日线上问题定位](tasks/daily-incident-analysis/status.md) | 01a205f3-f184-7f41-99c1-4e4eba2f2c3d | 12-03 11:24 | 第 4、8、9 行按需取样 | 已调整五份本地案例的归因表 |
| [故障后: 每日服务水位看板](tasks/service-utilization-dashboard/status.md) | 01a20614-1478-7dd1-8575-2ecaedd6f305 | 12-03 10:28 | 第 10 行主办 | 水位看板 v79 已纳入 nhi-public-dynamo 容量 |
| [故障中: grafana监控-报警-群处理](tasks/grafana-alert-response/status.md) | 01a23627-dbde-79a3-9692-c911f4ac12d2 | 12-03 10:30 | 已认领监控工作入口 | 监控看板 v8 回读确认 |
| [故障后: MTL(metrics, trace和logs)根因定位](tasks/metrics-traces-logs-analysis/status.md) | 01a239be-8256-7dc0-aa27-48c1c8288ddb | 12-03 19:10 | 第 9 行验证 | 12 月 2 日 14–15 时核对 16 个日志序列，目标服务该时窗无容器日志 |
| [故障后: 线上问题周期汇总和指标关联](tasks/incident-metrics-review/status.md) | 01a23b2c-d912-7fe2-9606-b79cae535c9d | 12-04 10:04 | 第 8 行主办，为第 5 行提供素材 | SLA 三列看板已核对 18 张卡片 |

## 陈昕当前负责的任务

| 原表行号 | 今天要交付什么 | 主办 session | 当前进展 | 证据或产出 | 下一步 |
|---|---|---|---|---|---|
| 4 | 12 月 3 日日报对账 | 每日SLA日报和周报 | 日报和案例已落盘 | [日报](../../daily-report/2026-12-03/index.html)、[5xx 案例](../../daily-report/cases/2026-12-03-5xx.md) | 用同口径请求总数、5xx 数复算可用率，记录数据来源 |
| 5 | 留存本周问题与指标的对应关系 | 每日SLA日报和周报 | 有上周成品 | [11 月 23–29 日周报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=rse-1324810121694347264) | 汇入第 8 行已核实数据，标明问题影响窗口 |
| 6 | 盘点可复用出报组件 | 每日SLA日报和周报 | 已找到脚本和模板 | [生成脚本](../../daily-report/run_report.py)、[模板](../../daily-report/report-template.html) | 核对输入、运行环境、复算和发布入口 |
| 8 | 整理周期问题与 SLA 指标的对应记录 | 线上问题周期汇总和指标关联 | 已核对 18 张 SLA 卡片 | [SLA 三列看板](https://github.com/orgs/nhcf/projects/8/views/6) | 关联重点问题的业务、模型、时间窗与指标，供第 5 行周报引用 |
| 9 | 留存 12 月 3 日 DeepSeek-V4.1-Flash-1017 一条 504 可回放样本 | 全链路trace(网关) | 有历史可查询样本，当日样本待取 | [网关链路入口](../../full-otel-trace/README.md)、同日 5xx 案例 | 记录请求 ID、trace ID、查询时间窗和复查步骤，再交 MTL 会话验证 |
| 10 | 提供可复查的每日服务水位数据与看板 | 每日服务水位看板 | 看板 v79 已纳入 nhi-public-dynamo 容量 | Grafana 看板 sglang-model-service-waterlevel，版本 79 | 留存重点模型的查询时间窗、容量口径与水位读数 |

12 月 3 日统计日的日报文件于 12 月 4 日 08:04 更新，5xx 案例于 09:46 更新。科研业务共 1,189,483 条有效请求，其中 3,415 条 5xx。DeepSeek-V4.1-Flash-1017 有 2,270 条网关等待上游超时。12 月 4 日是否持续、线上指标是否恢复均待同口径数据验证。本次仅初始化，尚未派工。

## 需要陈昕协调的事项

原表文件仍为空，补齐后可核对原始任务描述。当前六项任务均可按已确认的归属推进。
