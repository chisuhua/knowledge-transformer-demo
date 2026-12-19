# 验收报告 · compiler-gate-domain-param

> **判据来源**：`openspec/changes/compiler-gate-domain-param/proposal.md` § Acceptance（G1–G7）
> 与 `docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md` § Verification（AC1–AC7）的映射。
> **基线（BASE）** = `021ce06`（本 change 实现前的最后一次主仓提交）；**HEAD** = `29a51a6`。
> **判定**：本地验收（角色内建 1–5 步）—— 未走 `rdd-verifier` skill（分流三条件未全部命中：
> P3 archive gate 未触发 ⇒ 其 verdict cache 尚不存在）。

---

## 1. 编译 / 静态检查

| 判据 | 命令 | 结果 |
|---|---|---|
| 无语法告警 | `python3 -W error::SyntaxWarning -m unittest discover -s compiler/tests` | ✅ 通过（无告警） |
| pyflakes（本次新增/修改文件） | `python3 -m pyflakes compiler/tests/{domain_gate_registry,gate_parity_snapshot,test_domain_gate_registry}.py` | ✅ 无输出（干净） |
| openspec 结构 | `openspec validate compiler-gate-domain-param` | ✅ valid（`skip_specs: true`） |

⚠️ `test_prompt_rollout_gate.py` 的 4 条 pyflakes 告警（未使用的 import / 局部变量）
**在 BASE 侧同样存在** ⇒ 非本次引入，不在本 change 范围（改动最小化 ⇒ 不顺手清理）。

## 2. 单元测试

| 判据 | 命令 | 结果 |
|---|---|---|
| 全量回归 | `python3 -m unittest discover -s compiler/tests` | ✅ **309 tests OK** |
| 用例数不低于基线 | BASE=272 → HEAD=309 | ✅ +37 |
| 无新增 skip | `-v` 输出中真实 skip 计数 | ✅ HEAD=0 / BASE=0 |

## 3. 集成 / 端到端（AC1 parity —— 跨提交对照）

**G1 判据**：「以 BASE 与 HEAD **两侧**分别取快照并逐项相等 ⇒ 断言须用**命令**表达」。

```bash
# BASE 侧（实现前的基线提交）
git archive 021ce06 | tar -x -C /tmp/base
cp compiler/tests/gate_parity_snapshot.py /tmp/base/compiler/tests/
python3 /tmp/base/compiler/tests/gate_parity_snapshot.py /tmp/base > /tmp/base.json
# HEAD 侧
python3 compiler/tests/gate_parity_snapshot.py > /tmp/head.json
diff /tmp/base.json /tmp/head.json     # 期望：无输出
```

**结果**：✅ `diff` **无输出** ⇒ 两侧快照**逐字节相等**。

快照取值口径（`gate_parity_snapshot.py`）：

| 键 | 内容 |
|---|---|
| `domain_matrix.matrix` | 五项前置取值（全 `pass`） |
| `domain_matrix.reasons` / `.preconditions` | **逐项文案**（含 `detail` 全文） |
| `domain_matrix.in_scope` | `true` |
| `active_gate_violations` | 违规集合（排序后；AC1 要求「集合相等」，顺序不属契约） |

⚠️ 「BASE = `021ce06`」与分支声明的 base `f9778c4` 的关系：`f9778c4` 是主仓上
**纯 openspec 元数据**的提交（同步 change artifacts + 补 `skip_specs`），
**未触及** `compiler/tests/**` ⇒ 两者的门禁实现字节一致 ⇒ 以 `021ce06` 作 BASE
与以 `f9778c4` 作 BASE 等价（已核：`git diff 021ce06 f9778c4 -- compiler/` 为空）。

## 4. 边界与错误路径

| 边界 | 判据（用例名） | 结果 |
|---|---|---|
| 未登记域（磁盘有 manifest、表里没有） | `test_unregistered_domain_is_reported` | ✅ |
| 登记失效 · 路径不存在 | `test_broken_registration_is_reported` | ✅ |
| 登记失效 · `domain` 字段与目录名不符 | `test_manifest_domain_mismatch_is_reported` | ✅ |
| 登记失效 · lockfile 等式链不匹配 | `test_lockfile_mismatch_is_reported` | ✅ |
| 登记失效 · manifest 在运行时根外 | `test_manifest_outside_runtime_root_is_reported` | ✅ |
| 登记失效 · **表键指向别域的 manifest** | `test_registration_pointing_to_another_domain_is_reported` | ✅ |
| 域包残缺（目录在、无 manifest） | `test_broken_domain_package_is_reported` | ✅ |
| 阴性对照（无失配 ⇒ 空集合） | `test_clean_tree_has_no_violations` | ✅ |
| 逆序回退（先退表、manifest 仍在）必被报出 | `test_rollback_order_reversed_is_reported` | ✅ |
| 证据按域取（plan/exec 未登记证据 ⇒ `N/A`） | `test_registered_domain_without_evidence_is_na_even_if_other_domain_is_fresh` | ✅ |
| 证据不外借 | `test_evidence_path_is_taken_per_domain` | ✅ |
| 门禁入口无绕过开关 | `test_public_entry_has_no_ignore_switch` / `test_gate_call_path_uses_public_entry` | ✅ |
| 跨树不复用模块实例 | `test_sibling_singleton_does_not_leak_across_trees` / `test_kernel_module_follows_the_tree_that_uses_it` | ✅ |
| 门禁不吸收域判定谓词（含阳性/阴性对照） | `GateAbsorbsNoDomainPredicateTests`（4 条） | ✅ |
| 谓词词表抽取完整性 | `test_predicate_extraction_is_complete` | ✅ |
| 调用方清单 + 运行时层未关闭 + 文档不得夸大 | `ClosureScopeRegistrationTests`（4 条） | ✅ |
| 资源释放（临时树清理） | 跨树判据用 `tempfile.mkdtemp` + `finally: shutil.rmtree` | ✅ |

## 5. 遗留清扫复核

| 项 | 检查 | 结果 |
|---|---|---|
| TODO / FIXME / XXX | `grep -rn "TODO\|FIXME\|XXX"` 于本次新增/修改文件 | ✅ 无 |
| 临时调试日志 | `grep -rn "print("` | ✅ 无（4 处 `print` 是**子进程脚本的观测输出**，有意为之） |
| 注释掉的代码块 | 人工核对 | ✅ 无 |
| 被 skip 的测试 | `-v` 输出 | ✅ 无 |
| 未替换的 mock | 人工核对 | ✅ 无（未引入 mock） |
| 临时代码 / fallback 分支 | 人工核对 | ✅ 无（`ignored_dirs` 的测试注入入口已改为**私有名**） |

## 6. 判据逐条结论

| 判据 | 结论 | 依据 |
|---|---|---|
| **G1 / AC1** design parity | ✅ 通过 | §3：BASE 与 HEAD 两侧快照逐字节相等（命令表达） |
| **G2 / AC2** 三类失配 | ✅ 通过 | §4：三类各一支 + 登记失效 4 支反例；走运行时入口（运行时根外反例可证非裸 `json.loads`） |
| **G2 / AC4** 回滚可判 | ✅ 通过 | §4：逆序回退必被报为「未登记域」 |
| **G3 / AC6** 按域取证据不串域 | ✅ 通过 | §4：plan/exec 仍 `N/A`（design 证据新鲜时） |
| **G4 / AC5** 门禁不吸收域谓词 | ✅ 通过 | §4：词表扫描 + 阳性/阴性对照 + 抽取完整性 |
| **G5 / AC7** 不夸大关闭范围 | ✅ 通过（登记落点见下） | §4：调用方清单 / runner 不调用 / 文档负向断言 |
| **G6** 两处集合 + lockfile 守卫 | ✅ 通过 | `test_prompt_rollout_gate.py` 两侧独立集合相等；`test_prompt_manifest.py` 覆盖全部已登记域 |
| **G7** 回归绿 + 无新增 skip | ✅ 通过 | §2：309 OK（基线 272）、skip=0；SHA256SUMS 6/6 |

### G5 登记落点的显式说明

G5 要求「调用方清单被登记」+「运行时层未关闭被**显式登记**」+「文档不得夸大」。
本 change 的 In Scope 限定「只碰 `compiler/tests/**`」，而 `docs/architecture/**`
属 `.rddf/config/arch-docs.json` 的 `arch_paths`（**architect 写集**）⇒ 本 change
**未**代改 architect 的机制文档，改为**在契约测试侧把该事实变成可执行判据**
（`ClosureScopeRegistrationTests`），并在 `design.md` §4 显式登记该落点与
「机制文档的对应登记属 architect 写集 ⇒ 由 architect 在 ADR 转 `Accepted` 时一并处理」。

⚠️ 若验收方要求「登记必须落在机制文档本身」，则该项需**切 architect** 补写
`docs/architecture/prompt-artifact-layer.md` §5 —— 属**跨角色动作**，非本 change 的越权代劳范围。

## 7. 审稿记录

| 轮次 | 结论 | 处置 |
|---|---|---|
| critic 第 1 轮（实现增量） | `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / **零 BLOCKER**；8 条 SHOULD_FIX + 5 条 NITS | #2 / #3 / #4 经复现确认为**真缺口** ⇒ 全部修掉并加反例；其余补齐（提交 `ed71b39`） |
| critic 复审轮（只判闭合 + 新 diff） | `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / **零 BLOCKER**；8 条 **全部闭合**；留 2 条同类残余（裸名单例 / `OSError` 形态）+ 3 条 NITS | 2 条残余 + 1 条 NIT 已修（提交 `29a51a6`）：`test_prompt_manifest` 改路径键（双实例消除）、前置分支捕获扩为 `(ValueError, OSError)`、运行时根外用例的注入路径改为末两段仍是 `domains/plan`（判别力归位） |
| — | — | ⚠️ **critic 预算已用满 2 轮**（同一 change 上限）⇒ `29a51a6` 之后**未再调复审**，改由本报告的机械证据自查（309 OK / parity 逐字节相等 / SHA 6/6） |

### critic 复审后残余项的处置明细（提交 `29a51a6`）

| 残余 | 实测（修前 → 修后） |
|---|---|
| 裸名 registry 键 ⇒ 进程内两个实例 | `sys.modules` 中同时存在 `domain_gate_registry` 与 `domain_gate_registry@…` ⇒ 修后**只剩路径键**，指向**单一实例** |
| manifest 路径指向**目录** ⇒ `IsADirectoryError` 抛出 | 修前抛异常 ⇒ 修后返回 `['plan: 登记的 manifest 不存在（登记失效）: …']` |
| 运行时根外用例的判别力被表键预检接管 | 注入路径改为 `compiler/domains/plan/elsewhere/manifest.json` ⇒ 表键预检**不**触发，并加断言确认违规信息**非**「指向别域」 |

## 8. 已用轮次

- 本地验收轮次：**1**（判据来源 = proposal § Acceptance；未走 `rdd-verifier` skill）。
- 架构面 critic：**2** 轮（第 1 轮实现增量 + 复审轮）—— **已用满**「每 change 2 轮」预算
  ⇒ 复审后的残余修复（`29a51a6`）不再触发复审轮，改由本报告的机械证据自查。
