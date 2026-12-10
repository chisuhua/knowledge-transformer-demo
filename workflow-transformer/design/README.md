# 设计编译器 · 可运行参考实现

把用户需求编译为**架构文档 + 架构决策记录（ADR）+ 追溯图**的多智能体系统的确定性内核与回归测试集。

本目录是方案的**可执行部分**：图校验、artifact 投影、面向用户的台账投影，以及五领域回归测试集。
完整设计说明见同包内 `设计编译器架构方案.md`。

---

## 1. 快速开始

依赖：Python 3.10+、`jsonschema` 4.18+（含 `referencing`）。无需其他第三方库。

```bash
pip install jsonschema

# 跑单个案例的四级验证
bash design/run_all.sh design/case/graph.json

# 跑全部五案例 + 26 项回归测试
bash design/run_regression.sh
```

`run_regression.sh` 任一环节失败即非零退出，可直接接 CI。

---

## 2. 目录结构

```
design/
  schema/                     11 份 JSON Schema（Draft 2020-12）
    common.schema.json          公共枚举与信封（枚举单一定义）
    graph.schema.json           追溯图结构：16 类节点 / 27 类边
    spec / driver-set / option / decision-matrix
    adr / design / arch-doc / work-breakdown / intent-brief
  validate.py                 图校验：结构 + 端点规则 + 12 条不变量
  project.py                  图 → 11 份 artifact（含内容寻址依赖，fail-closed）
  check_artifacts.py          artifact schema 校验 + 与图往返一致 + 哈希链
  ledger.py                   图 → 两份用户台账（纯函数，无时间戳）
  check_ledgers.py            台账 hash 比对 + 条目完整性 + 外部约束守卫
  mk.py                       案例构造助手（自动派生可推导的边）
  run_all.sh                  单案例四级验证
  run_regression.sh           全量回归
  handoff.py                  导出 DesignHandoff（设计 → 实施计划 契约）
  check_handoff.py            契约校验 J1–J7
  tests/test_regression.py    34 项测试：Positive / Negative / Contract / LedgerGuards
  sample/ case/ case2/ case3/ case4/
    graph.json                  该案例的追溯图（唯一事实源）
    artifacts/*.json            由图投影出的 11 份产物
    台账-需求.md                 面向用户：你说的 vs 我理解的
    台账-决策.md                 面向用户：你选了什么、我替你定了什么
```

---

## 3. 五个领域案例

刻意选取约束形态差异大的领域，避免「只对一条需求成立」。

| 案例 | 领域形态 | 规模 | 独特压力点 |
|---|---|---|---|
| `sample` | 单用户工具（离线笔记） | 37 节点 / 79 边 | 纯文件、零依赖 |
| `case` | 单用户 + 隐私（个人账单） | 43 / 89 | 用户选择削弱自己的硬需求 |
| `case2` | 儿童 + 外部合规（识字启蒙） | 52 / 103 | 主体无法表达、法规约束 |
| `case3` | 多主体（独居老人用药） | 41 / 78 | 代述、代决、主观感受不可测 |
| `case4` | 并发一致性（门店高峰点单） | 46 / 87 | 断网可用 vs 绝不超卖 |

另含三个反例图，用于证明检查会拦截：
`sample/graph-broken.json`、`sample/graph-pregate.json`、`case/graph-nodegate.json`。

---

## 4. 十二条不变量

全部为图算法，零模型调用。

| 编号 | 名称 | 检查内容 |
|---|---|---|
| I0 | 出处 | `stated` 须有本人原话；`proxy_stated` 须有他人原话；`inferred` 须有依据且不得高置信 |
| I1 | 覆盖性 | 每个 NEED 派生 REQ；每个 REQ 有 ELEM 承载 |
| I2 | 依据性 | `ADR → DESIGN → ELEM` 三级链完整；负面后果全部有缓解；候选均已归属 |
| I3 | 闭合性 | 接口双向配对；依赖与 supersedes 无环 |
| I4 | 来源性 | DRIVER 可上溯 REQ / ASSUME / EXT；MS 绑定验收判据 |
| I5 | 归属性 | CHOICE 非 pending；NEED 有置信度与证伪条件 |
| I6 | 意图承接 | 每个 NEED 至少被一个候选方案 `serves` |
| I7 | 约束一致性 | 已选选项削弱硬需求时，必须有 ADR `relaxes` 记录 |
| I8 | 外部约束 | EXT 必须有出处；由 EXT 支撑的 REQ 不可被放宽 |
| I9 | 主体归属 | 主体存在；无法表达者不得标自述；代他人决策须有依据 |
| I10 | 可测性 | 每个 DRIVER 有测量方式；不可客观验证须给代理指标 |
| I11 | 资产来源 | 外部资产的来源 / 授权 / 复核方式均非空 |

---

## 5. 测试矩阵（34 项）

| 类别 | 数量 | 作用 |
|---|---|---|
| **Positive** | 2 | 五案例图校验全绿；四级流水线退出码全 0。防止模型严到把真实需求拒掉 |
| **Negative** | 22 | 每条不变量配一个变异，变异后**必须**出现指定 FAIL 文案 |
| **Contract** | 8 | DesignHandoff 的 J1–J7 各配一个反例 |
| **LedgerGuards** | 2 | 外部约束必须对用户可见且不得混入「假设」；代他人决策须标委托关系 |

**防常绿的核心是 Negative**：判定方式不是「跑一遍没报错」，而是「故意破坏后必须报错」。
若变异后仍然通过，说明该检查是空的，测试失败。

```python
def assertCaught(self, case, mutate, needle):
    g = load(case); mutate(g)
    got = fails(run_graph(g))
    self.assertTrue(any(needle in m for m in got),
                    f"期望命中 {needle!r}，实际 FAIL={got}")
```

---

## 6. 三条工程约束

**图是唯一事实源。** 所有 `.md` 与 `artifacts/*.json` 都是投影，永不回写图。
投影产物头部带 `graph_hash`，手改会被 `check_ledgers.py` 检出。

**投影是纯函数。** 不含时间戳、不读环境，同一张图永远产出同一份文本，因此可缓存、可 diff、可进版本控制。

**fail-closed。** 图未通过校验时 `project.py` 直接中止，不产出任何 artifact；
schema 校验失败不猜、不补默认值、不把截断当成功。

---

## 7. 已知限制

- 十二条不变量全部是**结构检查**，无法判断内容质量。例如验收判据写「启动要快」在结构上完全合规。
- `DRIVER.measurement.method` 目前是自由字符串，填「人工核查」即可通过 I10。语义校验层尚未实现。
- `schema_version` 字段已存在，但**没有迁移器**，旧图升级仍需手工改。
- 语义节点（NEED 推断、候选生成、评估矩阵）在本参考实现中是人工填写的夹具，尚未接入真实模型。