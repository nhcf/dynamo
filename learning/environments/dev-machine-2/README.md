# 开发机 2

| 任务 | 入口 | 执行范围 |
| --- | --- | --- |
| ACK Dynamo 部署与 Trace | [ack-LB97i2CZNR 部署记录](../../full-otel-trace/ack-LB97i2CZNR/dynamo/dynamo-test-deployment.md)、[请求面清单](../../full-otel-trace/ack-LB97i2CZNR/trace/request-plane-trace-checklist.html)和[验证记录](../../full-otel-trace/ack-LB97i2CZNR/validation/07-verification-report.md) | 先按任务确认具体 ACK 集群。现有清单和快照记录的是 `ack-LB97i2CZNR`，其他 ACK 集群需核对自身资源。 |
| ACK 指标与看板 | [Dynamo Grafana 看板](../../nhi-dashboard/ack-LB97i2CZNR/dashboard/README.md) | 查询指标和核对现有看板。线上更新使用看板文档中的部署入口。 |
| v5000 后端 | [v5000 后端调查案例](https://github.com/nhcf/dynamo/blob/f388eafa156055a55f461268dc29760ec0a556f7/learning/daily-report/cases/2026-11-26-5xx.md)与 [Mooncake Master 看板](../../mooncake/dashboard/README.md) | 按集群、作业和时间窗定位后端实例。Mooncake 看板默认指标集群标签为 `v5000_prod_ack01`，执行 Kubernetes 命令时另行核对 kubeconfig context。 |

涉及 maas-prod、maas-dev 或日报数据库时，按[跨机交接](../README.md#跨机交接)使用[开发机 1](../dev-machine-1/README.md)的对应入口。
