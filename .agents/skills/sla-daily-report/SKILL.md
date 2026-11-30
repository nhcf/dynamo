---
name: sla-daily-report
description: 生成、补跑、找回、验收或发布之江实验室模型服务的 SLA 日报，并将已核验的日报汇总为周报或区间报表。适用于 Higress Loki 取数、指标及 HTML 维护、本机定时报送与智算开放服务平台报表广场的读写。
license: Apache-2.0
metadata:
  author: Dawn-42
  tags:
    - sla
    - reporting
    - observability
---

# 模型服务 SLA 日报

从仓库根目录执行。当前模型路由与默认阈值以生成脚本为准。修改统计口径时同步方案、脚本和模板。找回历史日报或汇总周报时，优先使用已发布的原版快照。

按业务日追查 5xx 并写入故障记录时，使用 [sla-5xx-case](../sla-5xx-case/SKILL.md)。

- [日报方案](../../../learning/daily-report/report.md)记录指标、模型映射和展示要求。
- [生成脚本](../../../learning/daily-report/run_report.py)查询 Higress Loki、计算 SLA 并写入独立 HTML。
- [HTML 模板](../../../learning/daily-report/report-template.html)控制页面布局和统计口径说明。
- [定时发布入口](../../../learning/daily-report/publish_daily_report.py)执行预发和正式两个阶段。
- [报表广场操作说明](../../../learning/daily-report/zjic-report-upload/SKILL.md)记录单日与区间上传、凭据和签名规则。

## 生成和验收

默认取北京时间前一完整自然日。补跑传 `--date YYYY-MM-DD`，验收时可用 `--output-dir` 指定临时目录。

```bash
python3 learning/daily-report/run_report.py
python3 learning/daily-report/run_report.py --date 2026-11-18
```

取数窗口为北京时间当日 00:00 至次日 00:00，不含结束时刻。脚本串行查询 Loki，按路由和 Chat Completions、Messages 的 POST 接口筛选。匹配目标路由的 zero2x 请求计入。模型范围为科研看板六个模型加 `021SFM-32B-Thinking`，其 Higress 路由为 `021-guarantee-litellm-service-021sfm-32b-thinking`。

| 指标 | 一期判定口径 |
|---|---|
| 请求可用率 | 1 减去全天 5xx 条目数除以有效请求条目数。有效请求取 2xx、3xx、5xx，日报目标 ≥ 99.5%。 |
| 流式请求 TTFT 达成率 | 有有效首段计时的流式请求按外部请求 ID 去重。网关首次流式响应体回调耗时 ≤ 5 秒的请求占比目标为 ≥ 95%。 |
| 流式请求 TPOT 达成率 | 纳入无网关异常标记、HTTP 2xx、有有效首段和流关闭计时且至少输出两个 Token 的去重流式请求。使用 `(流关闭耗时 - 首段耗时) / (输出 Token 数 - 1)`。阈值为 ≤ 50 ms/token，Kimi-K3 为 ≤ 200 ms/token，阈值内占比目标为 ≥ 95%。 |

延迟指标排除缺少所需计时或 Token 数据的请求，审计明细保留缺数。无有效样本时该项暂无法判定。逐模型按未舍入比例判定，任一有效指标未达标则综合未达标，三项均达标则综合达标，其余为暂无法判定。

日报设 429 响应明细表，只展示有 429 的模型并按 429 条目数降序排列。429 比率以全部匹配网关日志条目数为分母，用于诊断。请求可用率基于全天有效请求直接计算，5 分钟窗口可用性沿用独立可用性报告。

检查 `learning/daily-report/YYYY-MM-DD/index.html` 的页内标题“实验室科研模型服务”、完整北京时间统计区间、七个模型、按匹配日志条目数降序的顺序、分子分母和综合状态。页首只展示统计区间。汇总 JSON 内联在 `report-data` 中，生成时间保留在数据内用于追溯。每个日期保留一份可离线打开的 HTML。排查取数差异时先对照同窗的 Loki 路由及状态码计数，再查看明细中的缺字段、重复 ID 和冲突 ID。分页或取数失败时应保留已有日报，排查后再补跑。

## 读取和找回已发布报表

优先用 [read_report.py](../../../learning/daily-report/zjic-report-upload/read_report.py)。从同环境的发布回执取 `reportId`（`rse-…`）、`origin` 和 `sha256`。默认优先使用正式原版，用户指定环境时用对应回执。只有区块 ID 时，用 `blocks --keyword` 或 `reports --block-id` 查询。查询需要有区块查看权限的 `ZJIC_ACCESS_TOKEN`（`AT-…`），需要指定门户时注入 `ZJIC_PORTAL_ID`。从返回的 `period.type`、`period.start` 和 `period.end` 匹配期次。历史单日记录也可能只提供 `reportDate`。区间与单日可以有相同的结束日。

下载默认使用签名模式。有期次 ID 即可用同环境的 AK/SK 下载。签名绑定当前 `reportId`，SK 只参与本地计算。有授权登录态时也可用 `download --auth session`。在命令中将全局 `--origin` 放在子命令之前。

```bash
python3 learning/daily-report/zjic-report-upload/read_report.py \
  --origin https://zjic.zhejianglab.com \
  download --report-id "$report_id" --output "$output_path"
```

先保存到临时路径，核对 `status=downloaded`、`reportId` 和 `sha256`。有发布回执时比对文件摘要。也可用 [download_report.py](../../../learning/daily-report/zjic-report-upload/download_report.py) 的 `--expected-sha256` 在保存前校验。恢复日报前解析 HTML 内联 `report-data`，核对业务日期、窗口和模型范围。核验后将缺失的原版放回 `YYYY-MM-DD/index.html`。已存在且内容不同的本地文件先保留并核对修订版本。

需要补环比时，先按上述方式恢复前一日报，再用预发入口的 `--reuse-existing` 重算当日洞察。该入口读取本机前一日 HTML，因此平台上有发布回执时也要确认本地文件可读。原版与可用备份都无法取得时，才从 Loki 补取，并与原取数记录或可用计数核对完整性。

## 定时生成与发布

发布日期和时间使用北京时间。每天发布前一完整自然日的日报。

| 时间 | 阶段 | 目标 |
|---|---|---|
| 08:00 | 生成含数据洞察的日报并校验后上传 | `https://pre-zjic.zhejianglab.com`，区块 `rsb-1320473654566223872` |
| 09:30 | 核对同日期的预发结果，上传同一份含数据洞察的 HTML | `https://zjic.zhejianglab.com`，区块 `rsb-1320818356024680448` |

两套环境分别注入各自的 AK/SK。两套环境的日报均包含数据洞察，覆盖5xx 条目最多的模型及其主要状态码、TTFT 与 TPOT 各自的超阈值贡献，以及同模型同口径指标较前一日的最大百分点变化。缺少前一日数据时标明无法对比。添加洞察时验证指标和判定保持一致。预发结果不明确时先核实状态并处理异常。

版式验收检查「数据洞察」位于统计区间下方、模型指标表之前。洞察中提到的当日 SLA 未达标模型名称标红。429 响应明细使用独立表格。

本机 cron 分别以 `# dynamo-sla-daily-report-pre` 和 `# dynamo-sla-daily-report-prod` 标识，调用 `publish_daily_report.py pre` 和 `publish_daily_report.py prod`。用 `crontab -l` 和 `~/.local/state/dynamo-sla/cron.log` 核实运行。两个阶段共用 `~/.local/state/dynamo-sla/cron.lock`。维护时按标识更新并保留其他任务。

定时入口从仓库外的 `~/.config/dynamo-sla/credentials.json` 按环境读取 `ZJIC_ACCESS_KEY` 和 `ZJIC_ACCESS_SECRET`，文件权限为 `0600`。成功回执保存在 `~/.local/state/dynamo-sla/YYYY-MM-DD.{pre,prod}.json`。预发回执记录 `includesDataInsights` 和实际上传文件的 `sha256`。正式任务校验同日预发回执中的区块、洞察标记与当前 HTML 摘要，再上传同一份文件。手动执行对应阶段可传 `--date`，预发复用已生成的 HTML 时另传 `--reuse-existing`。

## 周报和其他区间报表

用户未给出周报日期时，取最近七个完整的北京时间自然日。按日期读取并核验现有日报，缺失时先找回已发布的原版。保留每个业务日的数据来源和阅读入口，记录完整覆盖的日期。只有部分日志的日期不参与汇总，在页首注明缺失日期和实际覆盖天数。部分覆盖时将 SLA 判定标为已覆盖日期的结果。

按模型和同一口径汇总日报原始分子、分母后计算比例和判定。请求可用率用每日 HTTP 状态码计数按当前口径复算，TTFT、TPOT 使用各日报已去重的有效请求计数，429 单列。核对日报间的服务路由、时间窗口、筛选和阈值，遇到不可比数据时标明原因。周报展示汇总、逐日趋势与主要异常，统一保存为 `learning/daily-report/weekly/开始日_结束日/index.html`，数据内联。

## 手动发布与区间发布

临时发布或补发按用户指定的环境、区块和业务日期执行。定时发布按上表执行。

用 [upload_report.py](../../../learning/daily-report/zjic-report-upload/upload_report.py) 发布已验收的 HTML。通过运行环境注入目标环境的 AK/SK，凭据不写入文件或日志。单日传 `--report-date`，区间传 `--range-start` 和 `--range-end`，两端均为报表覆盖的业务日期。页面可将区间结束时刻显示为结束业务日的次日 00:00。先用 `--dry-run` 核对文件、日期、区块和摘要，随后去掉 `--dry-run` 上传。单文件 HTML 无需 `--entry-file`。

```bash
python3 learning/daily-report/zjic-report-upload/upload_report.py \
  --origin https://pre-zjic.zhejianglab.com \
  --block-id rsb-1320473654566223872 \
  --range-start "$range_start" \
  --range-end "$range_end" \
  --file "learning/daily-report/weekly/${range_start}_${range_end}/index.html" \
  --dry-run
```

上传成功后核对 `status=uploaded`、环境、区块、`reportId`、`revision`、`sha256` 和期次。区间回执需匹配完整的 `period={type,start,end}`。同区块同一期次会更新原版本。区间回执另存为 `~/.local/state/dynamo-sla/weekly-开始日_结束日.{pre,prod}.json`。若返回 `outcomeUnknown: true`，先查找该期次并核实远端版本和摘要，再决定是否重传。提供服务端返回的 `viewUrl`，并可通过签名下载核对平台保存的原文件。阅读路由返回 HTTP 200 只说明入口可达，登录后的渲染需要另行验证。

遇到嵌入页留白时检查模板内容宽度，并用返回的独立阅读页验证布局。只改布局时从原 HTML 的内联数据重渲染并对照指标与判定。用户要求加入人工确认等交互时，参考 [共享状态说明](../../../learning/daily-report/zjic-report-upload/shared-state.md)。平台共享 JSON 独立于下载的原文件，日报指标仍以内联数据为准。需要指定重发后的状态继承策略时，先核对本机上传脚本的 `--help` 和目标环境支持情况。当前上传脚本尚未提供 `--state-policy`。
