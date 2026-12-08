# 故障后: 线上问题周期汇总和指标关联

**状态**　待命

**最后更新时间**　2026-12-08T15:04:14+08:00（北京时间）

**Session ID**　`01a23b2c-d912-7fe2-9606-b79cae535c9d`

## 原表分工

- **第 8 行，共同负责。** 陈昕在本会话汇总周期内线上推理服务问题，把故障现象、影响窗口、网关 5xx 条数、业务请求分母与跟踪 issue 对齐。已完成 12 月 1–7 日问题报表和每日评论；长期负责的业务、模型、指标和交付周期待共同负责人确认。
- **第 5 行，提供周报素材。** 向「故障后: 每日SLA日报和周报」提供已核实的影响窗口、问题编号和同口径指标，由该会话主办周报。[主办会话状态](<../sla-reports/status.md>)

行号按 Session ID 与总控映射核对。任务原表目前为空，待补表后复核。[任务映射](../../task-map.md) · [原表](../../../sla-driver-issues.md)

## 最近交付

当前没有新派工。以下为实验室科研模型服务按北京时间自然日的结果。分母为 2xx、3xx、5xx 网关有效请求条数，zero2x 在各日问题报表中单列。

| 业务日 | 5xx / 有效请求 | 请求可用率 | 问题与证据 |
|---|---:|---:|---|
| 12 月 1 日 | 1,483 / 663,185 | 99.7764% | [问题报表](../../../../daily-report/cases/2026-12-01-5xx.md) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7366411156) |
| 12 月 2 日 | 1,603 / 1,305,017 | 99.8772% | [问题报表](../../../../daily-report/cases/2026-12-02-5xx.md) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7366420171) |
| 12 月 3 日 | 3,415 / 1,189,483 | 99.7129% | [问题报表](../../../../daily-report/cases/2026-12-03-5xx.md) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7398199415) |
| 12 月 4 日 | 1,544 / 2,776,743 | 99.9444% | [问题报表](../../../../daily-report/cases/2026-12-04-5xx.md) · [预发](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-04) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7503036906) |
| 12 月 5 日 | 587 / 2,111,039 | 99.9722% | [问题报表](../../../../daily-report/cases/2026-12-05-5xx.md) · [预发](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-05) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7503056070) |
| 12 月 6 日 | 2,868 / 924,795 | 99.6899% | [问题报表](../../../../daily-report/cases/2026-12-06-5xx.md) · [预发](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-06) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7503059391) |
| 12 月 7 日 | 3,218 / 780,135 | 99.5875% | [问题报表](../../../../daily-report/cases/2026-12-07-5xx.md) · [预发](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-07) · [当日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7503062567) |

12 月 4–7 日四份问题报表已回下载比对，四条 #1206 评论已回读核验。四日科研业务 8,217 条 5xx 中有 7,600 条为网关等待上游超时。12 月 7 日 zero2x 请求成功率 96.48%，其中 309 条为状态码 0，1 条为 401，5xx 为 0。

12 月 1–3 日的主要问题中，网关等待上游超时分别关联 237、862、2,342 条，共 3,441 条。可作为第 5 行周报的问题影响素材。量化单项修复收益还需取得上线时间和上线前后的可比流量。[#1221 网关超时](https://github.com/nhcf/NanHuInfer/issues/1221)

每日评论和问题报表共用「主要故障现象、当日观测、关联子 issue」三列。同一现象关联多张单只计一次。可复用现有日报、摘要脚本和两份操作说明。[日报目录](../../../../daily-report) · [摘要脚本](../../../../../.agents/skills/sla-5xx-case/scripts/summarize_5xx.py) · [日报 skill](../../../../../.agents/skills/sla-daily-report/SKILL.md) · [5xx skill](../../../../../.agents/skills/sla-5xx-case/SKILL.md)

Project #8 最近一次核对了 18 张 SLA 卡片，待处理 9、处理中 5、已完成 4。三列使用独立字段「SLA 阶段」；只修改原 Status 时需同步核对三列归属。[三列看板](https://github.com/orgs/nhcf/projects/8/views/6) · [未关闭问题及影响类别](https://github.com/orgs/nhcf/projects/8/views/5)

## 定时发布

已启用本机 cron，每天北京时间 09:15 处理前一完整业务日，读取 08:00 预发 SLA 快照，对账后发布预发问题报表和 #1206 同日评论。以 12 月 7 日数据试跑并核验同日重跑复用回执、评论。首次定时触发为 12 月 9 日 09:15。日志位于 `~/.local/state/dynamo-sla/5xx-case-cron.log`。[发布入口](../../../../daily-report/publish_5xx_case.py)

已接入钉钉群通知，在预发报表和 #1206 当日评论成功后发送摘要及链接。已用 12 月 7 日问题报表离线验证三项摘要、签名和同日去重。已配置陈昕指定的群机器人，使用 cron 环境发送 12 月 7 日摘要后取得钉钉成功回执。现已启用两个指定群机器人。第二群已成功补发 12 月 7 日摘要，原群回执复用。每天北京时间 09:15 发布预发问题报表与 #1206 评论并准备通知，周一至周五北京时间 13:30 向两个群发送前一自然日摘要（按星期排班），按业务日和群去重。新时间从 12 月 9 日生效，已回读 crontab 并离线验证两阶段交接。[通知入口](../../../../daily-report/dingtalk_case.py)

12 月 7 日 zero2x · 日常维护整体请求可用率为 **100.00%（8,503 / 8,503，5xx 为 0）**。群通知原先摘录了全部匹配请求的 2xx 成功率 96.48%。已改为与日报场景汇总共用计算函数，并取得两个指定群的更正发送回执。

13:30 推送前按评论编号回读 #1206 对应业务日的最新正文，将故障行和人工补充的关联子 issue 发往两群；场景整体可用率仍以已核验日报为准。评论读取失败时停止本次发送。

总控交接统一使用真实根目录 `learning/SLA-Manager`，八个子会话保留原路径入口。[会话任务映射](../../task-map.md)

## 下一步及所需反馈

日报清理与 Trace 核对已完成，总控确认本次提交范围为 learning。

1. 请陈昕与第 8 行共同负责人确认个人负责范围和交付周期，并向总控补充有内容的原表。
2. 第 5 行开始汇总时，按指定窗口向周报主办会话提供已核实的问题、业务分母、影响量和证据链接。12 月 3 日 DeepSeek-V4-Flash-0731 的 531 条 500 已有后续调查，其中 400 条关联 Router 失联和恢复，另有 131 条为 Router 向 Worker 发送失败。12 月 4–7 日的上游 500 仍需值班人员按同日请求核对后端错误。[12 月 3 日调查 #1246](https://github.com/nhcf/NanHuInfer/issues/1246)
3. 总控派工完成或状态有实质变化时更新本文件。无新任务时保留最近结果，状态记为「待命」。
