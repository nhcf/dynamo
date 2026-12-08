# 故障后：每日 SLA 日报和周报

- **状态**：待命
- **会话名**：`故障后: 每日SLA日报和周报`
- **Session ID**：`01a1ed5d-dd98-72b2-9fbc-018cec879545`
- **最后更新时间**：2026-12-08T14:21:21+08:00（北京时间）

## 职责与原表行号

| 原表行号 | 陈昕承担的工作 | 交付物 |
|---|---|---|
| 4（主办） | 生成并核验每日 SLA 日报。按业务、场景、模型核对请求数、5xx 数和指标分母，关联同日问题日报及已有故障证据。 | 同日 SLA 日报、5xx 问题日报及对账记录 |
| 5（主办） | 汇总同口径日报，保留周期内问题与指标的对应关系，标明影响窗口和覆盖范围，核验并按指定环境发布。 | SLA 周报及问题影响摘要 |
| 6（盘点） | 核对可复用出报组件的输入、运行环境、复算和发布入口。 | 生成脚本、场景配置、HTML 模板、发布入口和操作说明 |

行号与主办范围已按本会话 ID 在会话映射中核对。任务原表当前为空，待陈昕补充原表后复核行号。 [任务映射](../../task-map.md) · [任务原表](../../../sla-driver-issues.md)

## 当前工作与最近结果

当前没有新派发任务。12 月 3 日业务日的 SLA 日报已正式发布，5xx 问题日报已发预发，两个本地 HTML 的摘要均与对应发布回执一致。科研模型服务的 **1,189,483** 条有效请求中有 **3,415** 条 5xx，复算请求可用率 **99.7129%**。zero2x 的 **7,080** 条匹配请求中有 **7,075** 条 HTTP 2xx，复算请求成功率 **99.9294%**。DeepSeek-V4.1-Flash-1017 有 **2,270** 条网关等待上游超时，其持续性和恢复情况仍待验证。 [本地 SLA 日报](../../../../daily-report/2026-12-03/index.html) · [正式 SLA 日报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=2026-12-03) · [本地 5xx 分析](../../../../daily-report/cases/2026-12-03-5xx.md) · [预发 5xx 问题日报](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1322278571127263232&date=2026-12-03)

已完成新版日报样式调整。各场景的整体请求可用率框采用紧凑布局，展示实测值、可用率 SLO、5xx 总数和达标状态，首项与模型首列左对齐。科研组和 zero2x 的场景整体可用率 SLO 均为 ≥99.5%，12 月 3 日两个场景均达标。模型表隐藏综合 SLA 列，内联数据继续保留综合判定。12 月 3 日按 2xx、3xx、5xx 有效请求复算科研组 **99.71%**、zero2x **99.93%**，新版已发布到正式环境，预发、正式及本地 HTML 的摘要一致。 [查看预发日报](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320473656223872&date=2026-12-03) · [日报模板](../../../../daily-report/report-template.html)

已按 12 月 3 日验收的版式补发 12 月 1 日和 2 日 SLA 日报。两期均完成预发与正式回下载核验，原统计数据不变。 [12 月 1 日正式日报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=2026-12-01) · [12 月 2 日正式日报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=2026-12-02)

模板已将可用率 SLO 移至各场景整体可用率数值正下方。12 月 3 日已更新预发并回下载校验通过，内联数据一致。

问题日报保留故障与同日 SLA 指标的关联。最近已确认正式发布的周报为 11 月 23–29 日，覆盖 **7/7 天**，本地成品摘要与正式回执一致。 [正式周报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=rse-1324810121694347264)

第 6 行已盘点到上游 Higress Loki、业务日版本配置、HTML 生成、问题摘要提取和预发、正式发布入口。本机定时流程按北京时间 08:00 预发，09:30 核对预发回执和摘要后正式发布。 [生成脚本](../../../../daily-report/run_report.py) · [场景配置](../../../../daily-report/report_scenarios.py) · [HTML 模板](../../../../daily-report/report-template.html) · [发布脚本](../../../../daily-report/publish_daily_report.py) · [日报操作说明](../../../../../.agents/skills/sla-daily-report/SKILL.md) · [5xx 摘要脚本](../../../../../.agents/skills/sla-5xx-case/scripts/summarize_5xx.py)

已完成 11 月 30 日至 12 月 6 日 SLA 周报，7 份本地日报与正式回执摘要一致。汇总、分业务折线和周环比均按 SLA 请求可用率统一口径复算。周报保留全模型完整周对比。分业务趋势使用同一纵轴和 99.50% 红色 SLO 虚线，两项业务均为 7/7 天达标。周报已更新预发版本。模型汇总表移除了「全周判定」列，全模型可用率环比改善 +0.2678 个百分点以绿色粗体标记。上一版周报已通过预发和正式环境的回下载核对。最新本地版仅移除顶部「全周模型 SLA」卡片，已验证其余 HTML 内容逐字节一致。后续周报顶部的三张卡片与省略项已写入日报 skill 的周报章节。移除卡片后的版本已发布到预发和正式环境，两个环境的回下载文件均与本地 HTML 一致。 [本期周报](../../../../daily-report/weekly/2026-11-30_2026-12-06/index.html) · [预发周报](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320473654566223872&date=rse-1327611516499202048) · [正式周报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=rse-1327614445302251520)


zero2x 日常维护的模型 HTTP 指标自 2026-12-07 业务日起改用与科研场景相同的请求可用率，模型 SLO ≥ 99.5%，流式延迟仍按 P95。12 月 7 日 SLA 日报已基于原始快照重算并更新预发和正式环境。021SFM-32B-Thinking 为 3,321 / 3,321（100%），021SFM-236B-Thinking 为 5,182 / 5,182（100%），两者 5xx 均为 0。两个环境回下载的 HTML 与本地一致。 [预发日报](https://pre-zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320473654566223872&date=2026-12-07) · [正式日报](https://zjic.zhejianglab.com/control/dashboard/dataReport/reportSquare?report=rsb-1320818356024680448&date=2026-12-07)

## 下一步与所需反馈

- 接到新派工后，按同口径复算目标业务日数据，核对 12 月 3 日超时在后续是否持续。用可核验的请求分母、5xx 和时间窗口说明是否恢复。
- 第 5 行开始汇总时，由第 8 行「线上问题周期汇总和指标关联」负责人提供已核实的问题编号、影响业务或模型、时间窗口及对应指标证据。涉及 12 月 3 日的 504 根因时，由第 9 行网关 Trace 会话提供 Request ID、Trace ID 和可复查的查询窗口。
- 请陈昕补充有内容的原表，以复核第 4、5、6 行编号。当前没有需要阻塞交接的外部反馈。

此后每次完成总控派发任务或状态实质变化时更新本文件。无新任务时保留最近结果，状态记为「待命」。
