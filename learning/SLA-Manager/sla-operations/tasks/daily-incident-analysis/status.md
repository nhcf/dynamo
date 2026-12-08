# 故障后：每日线上问题定位

- **状态**：待命
- **会话名**：`故障后: 每日线上问题定位`
- **Session ID**：`01a205f3-f184-7f41-99c1-4e4eba2f2c3d`
- **最后更新时间**：2026-12-04T10:39:32+08:00（北京时间）

## 职责与原表行号

| 原表行号 | 陈昕承担的工作 | 交付物 |
|---|---|---|
| 4（按需支持） | 依据同日 SLA 快照与 Higress 日志，核对各业务和模型的 5xx 条数、指标分母及故障现象，按影响选出最多三项。 | 每日 5xx Case，按要求发布预发 HTML 和 #1206 每日评论。 |
| 8（按需支持） | 为周期性问题与指标关联提供已对账的日级记录，标明受影响业务或模型、时间窗、条数和跨日可复用的问题编号。 | 可供周期汇总引用的故障样本及子 Issue 链接。 |
| 9（按需取样） | 为网关 Trace 和 MTL 定位提供待查的模型、路由、状态码、错误签名和时间窗，协助选择可回放请求。 | 故障取样范围，以及可取得的 Request ID、Trace ID 或日志线索。 |

会话名和 ID 已与本机 Codex 索引核对。行号和分工来自总控映射，任务原表当前为空，待陈昕补充后复核。 [总控任务映射](../../task-map.md) · [任务原表](../../../sla-driver-issues.md)

## 当前工作与最近结果

当前没有新派发任务。最新可查交付为 12 月 3 日业务日的 5xx 问题日报，已落盘并发布到预发 Case 区块，本地 HTML 摘要与发布回执一致。科研模型服务有 **3,415 条 5xx**，前三项为 **2,342 条网关等待上游超时（504）**、**531 条 DeepSeek-V4-Flash-0731 上游返回的 500**、**511 条响应头前断连（503 UC）**，合计占 99.1%。超时和断连已分别关联子 Issue，531 条 500 的具体后端错误尚待定位。 [12 月 3 日 SLA 日报](../../../../daily-report/2026-12-03/index.html) · [本地 5xx Case](../../../../daily-report/cases/2026-12-03-5xx.md) · [预发问题日报](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-03) · [当日 GitHub 评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7398199415) · [504 子 Issue](https://github.com/nhcf/NanHuInfer/issues/1221) · [503 子 Issue](https://github.com/nhcf/NanHuInfer/issues/1202)

12 月 1 日和 2 日已按天发布预发 HTML 及独立 GitHub 评论。业务 HTTP 汇总沿用同日 SLA 口径，科研模型服务展示请求可用率，zero2x 展示请求成功率。现行技能按业务日维护 Case 和 #1206 评论，并以故障现象关联已有子 Issue。 [12 月 1 日 Case](../../../../daily-report/cases/2026-12-01-5xx.md) · [12 月 1 日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7366411156) · [12 月 2 日 Case](../../../../daily-report/cases/2026-12-02-5xx.md) · [12 月 2 日评论](https://github.com/nhcf/NanHuInfer/issues/1206#issuecomment-7366420171) · [5xx Case 技能](../../../../../.agents/skills/sla-5xx-case/SKILL.md) · [同日指标与 5xx 摘要脚本](../../../../../.agents/skills/sla-5xx-case/scripts/summarize_5xx.py)

## 下一步与所需反馈

- 接到新派工后，按目标业务日对账请求分母、5xx 和模型归属，核对前日故障是否复发。周期汇总需要时，交付已核实的问题编号、影响窗口、模型、条数及指标。
- 如总控安排续查 12 月 3 日的 504，由第 9 行「全链路 Trace（网关）」会话提供 DeepSeek-V4.1-Flash-1017 的 Request ID、Trace ID 和可复查时间窗，供 MTL 会话核验上游处理阶段。
- 如安排续查 531 条 HTTP 500，请 LiteLLM 或对应模型服务值班人员提供故障窗口内的部署 ID、错误类型及代表性调用记录，用于核对具体后端故障并补关联子 Issue。
- 请陈昕补充有内容的任务原表，以复核第 4、8、9 行。上述输入用于后续排查，当前交接已完成。

此后每次完成总控派发任务或状态有实质变化时更新本文件。无新任务时保留最近结果，状态记为「待命」。
