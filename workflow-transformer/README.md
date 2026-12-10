# 三层编译器工程包

把用户需求编译为架构文档与决策、再编译为实施计划与任务单、最后落到实施与独立验证的
**可运行参考实现**，含全部方案文档、JSON Schema、校验器、夹具与回归测试。

## 目录

```
三层编译器工程包/
├── run_all_system.sh            ★ 唯一入口：三层全量回归
├── README.md                    本文件
│
├── 设计编译器架构方案.md         v2.0 · 18 章
├── 实施计划编译器架构方案.md      v2.0
├── 执行域接口契约.md             v1.0 · 四份契约 + 状态机 + E1–E8
├── 实施者架构方案.md             v1.0
├── 验证者架构方案.md             v1.0
├── 执行域演练报告.md             WP-004 端到端演练与 7 处断点
│
├── design/                      【设计编译器】需求 → 架构文档 + ADR + 追溯图
│   ├── run_all.sh  run_regression.sh
│   ├── validate.py              I0–I11 十二条不变量
│   ├── project.py               图 → 11 份 artifact（纯函数、fail-closed）
│   ├── ledger.py                图 → 两份用户台账
│   ├── handoff.py               导出 DesignHandoff
│   ├── check_artifacts.py / check_ledgers.py / check_handoff.py
│   ├── mk.py                    案例构造助手
│   ├── README.md
│   ├── schema/                  12 份 JSON Schema
│   ├── tests/test_regression.py 34 项测试
│   └── sample/ case/ case2/ case3/ case4/
│         graph.json · handoff.json · 台账×2 · artifacts/×11
│         （另含 3 个反例图与 1 份法规误列证据）
│
├── plan/                        【实施计划编译器】handoff → 计划图 + 验证规格
│   ├── run_plan.sh
│   ├── cpm.py                   关键路径算法
│   ├── validate_plan.py         P1–P9 不变量
│   ├── gen_fixtures.py          计划夹具生成
│   ├── README.md
│   ├── tests/                   21 项测试
│   └── case2/plan.json  case4/plan.json
│
└── exec/                        【执行域】WorkOrder → Submission → Verdict → 归档
    ├── exec_kernel.py           E1–E8 + 状态机 + 不可变归档
    ├── gen_fixtures.py
    ├── tests/test_exec.py       16 项测试
    ├── case2/WP-004/            工作包闭环（含真实可执行代码与测试）
    └── exercise/                演练产物（被拒样本，与回归夹具物理隔离）
```

## 运行

```bash
pip install jsonschema          # 需要 Python 3.10+、jsonschema 4.18+
bash run_all_system.sh
```

## 当前验证状态

```
design   Ran 34 tests ... OK     五案例四级验证 + 五份接口契约 + 3 反例图拦截
plan     Ran 21 tests ... OK     CPM 单测 + P1–P9 反例 + 两案例校验
exec     Ran 16 tests ... OK     闭环 + E1–E8 反例 + 状态机 + 不可变归档
合计 71 项测试通过；29 条不变量各配反例；删光产物可重放。
```

## 规模

| 项 | 数量 |
|---|---|
| 可交付文件 | 136 |
| 代码 | 2688 行（9 个模块 + 4 个测试文件） |
| JSON Schema | 12 份（另含 1 份 handoff 契约） |
| 追溯图案例 | 5 个，合计 219 节点 |
| 不变量 | 设计 12 + 计划 9 + 执行 8 = 29 条，另有跨层契约 J1–J7 |

## 已知限制

- 十二条设计侧不变量全部是结构检查，拦得住"漏"，拦不住"空"——语义校验层尚未实现
- 计划与执行侧的语义节点（工作包分解、估算、抽取、判定）为人工夹具，未接入真实模型
- `schema_version` 字段已就位，但没有图迁移器
- 关键路径按总容量校验，按周期的资源排布未实现
