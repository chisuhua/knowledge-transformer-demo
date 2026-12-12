# roadmap

| change | 范围 | 状态 | 进入条件 |
|---|---|---|---|
| `design-adr010-carrier` | ADR-design-010 落地 + 五案例夹具补载体与 `assesses.note` | blocked | architect 裁决 010（尚未起草） |
| `design-projection-hardening` | 投影 fail-closed、`validate` 拆分、强制时钟、阶段视图与诊断通道、`check_artifacts` 双判定 | proposed | 无外部前置 |
| `design-e2e-runtime` | runner、`RoleExecutor`、patch 鉴权、事件台账与重放 | backlog | `design-projection-hardening`；真后端待 ADR-002 |
| `design-gate-machine` | G1/G2 状态机、逐子句激活、七条件、有界回退、stale 生命周期 | backlog | runtime 完成 |
| `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根与编号 | backlog | projection 完成；正式落点待 ADR-007 |
| `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗、Accepted 申请包 | backlog | 上述全部 + ADR-008（或降级口径） |

## 外部待决（architect）

- ADR-design-002 执行后端、004 created_at 规范化、005 handoff 是否 S7 必过、007 落盘命名空间、008 G1 与冲突披露展示面、010 机判载体。
- 其中 **010 与 008 尚未起草文件**；010 是 `design-adr010-carrier` 的内容，008 决定条件 6 的 (b) 半边。
