# 开发机与执行入口

以下是当前约定的访问范围。浏览仓库文件、阅读已有报告、离线重建教程可以在任一开发机完成。

| 目标 | 开发机 | 执行入口 |
| --- | --- | --- |
| `maas-prod`、`maas-dev`、SLA 日报数据库 | 开发机 1 | [MaaS、Trace 入库和 SLA 日报](dev-machine-1/README.md) |
| `ack-LB*`、`v5000` | 开发机 2 | [ACK 部署与 Trace、v5000 后端](dev-machine-2/README.md) |

在线操作从目标环境的入口进入。Kubernetes 命令显式指定实际的 kubeconfig context 和 namespace。查询数据库、Grafana 或报表平台时使用目标环境对应的数据源或发布地址。遇到入口中未列出的目标，先核对本机访问条件。

## 跨机交接

- **SLA 5xx 追到后端。** 开发机 1 按日报口径确认时间窗、模型、路由与失败计数。需要查 ACK 或 v5000 的 Pod、事件或 worker 日志时，把这批定位信息交给开发机 2。后端证据回填到原 [5xx 案例目录](../daily-report/cases/)。
- **Trace 跨 maas-dev 与 ACK。** 开发机 1 核对网关和 maas-dev 侧采集或入库，开发机 2 核对 ACK 的 Dynamo 和 Collector。用相同时间窗与 trace ID 对照，沿用[既有验收记录](../full-otel-trace/ack-LB97i2CZNR/validation/08-litellm-cross-cluster-integration.md)的链路背景。

交接记录包含目标集群和 namespace、带时区的时间窗、模型或路由、可用的 request ID 或 trace ID、已执行的只读检查、证据位置及待验证问题。访问凭据由执行环境提供。
