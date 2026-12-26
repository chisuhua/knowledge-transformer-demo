# 审稿档案 · knowledge-e2e-predicates.md §12 补 KG4 专属反例

> 落点：`docs/architecture/knowledge-e2e-predicates.md` §12（arch 档）
> 提交：`545e943`（master，+2/-1 行）
> 关联：`openspec/changes/knowledge-qa-e2e/proposal.md` V2b；
> `openspec/changes/knowledge-qa-e2e/design.md` §5 architect-owned deferral；
> `.rddf/reviews/knowledge-qa-e2e-verify.md`（首轮验收指出的真源缺口）

## 意图检查点

- **意图来源**：用户指令「切 architect，真源 `docs/architecture/knowledge-e2e-predicates.md` §12 还需补充 KG4 专属反例文字」；依据 proposal V2b 对 KG4 专属反例的钉死描述。
- **范围边界**：仅改 §12 机械守卫表文字（原「KG4 判别力守卫」行改名并补注记 + 新增「KG4 专属反例（候选集闭包判别力）」行）。不改 §7 KG4 判定式、§10 盲区、§11 开放项、不改 ADR/code/change 文件。
- **歧义处置**：意图明确，无 ≥2 种合理解读 ⇒ 未调 metis；**审查域**：其他审查（项目内架构文档，非治理面）。
- **oracle 前置**：已执行（见下）。

## oracle 第 1 轮

判定：`APPROVE`

- 确认原行属归因错位（样本红在 KG3、无法证明 KG4 判别力）；新行与 §7、§1.1 分码、§12 首行、proposal V2b 一致。
- 可选建议 1（采纳）：旧行「输入集内**另一个**片段」→「候选集（`C_q`）内**另一个**片段」，使「不红 KG4」前置条件自洽。
- 可选建议 2（未采纳）：越界码不附字面量，遵守 §7「不复制 code 映射表」纪律（「期望码 = KG4 的越界码」）。
- 已排除替代方案：只追加不更名（延续误归因）/ 替换旧反例（V2b 要求两条并存）/ 顺手改 §7 或 ADR（越界）。

## critic 第 1 轮（arch 档）

判定：`APPROVE`，`mergeable: yes`，`scope_exceeded: false`

- BLOCKER：无。SHOULD_FIX：无。
- 核对项：与 §7 判定式无第二份定义式；与 §1.1/§1.2/§12 首行/proposal V2b 一致；不改 KG4 判定式、不加谓词编号、不构成需 ADR 的方向性决策；`test_domain_gate_registry.py` 对真源仅做 `KG\d+` 抽取、全仓无脚本依赖旧行名。
- NIT：期望码字面量（遵守不复制纪律，未改）；文件实测 249 行（交接摘要曾误记 248→248，不影响文档）。

## 处置与验证

| oracle finding | 处置 |
|---|---|
| 可选建议 1（`C_q` 前置显式化） | **已改**（`545e943`） |
| 可选建议 2（附码字面量） | 不采纳（§7 不复制 code 映射纪律） |
| 范围外提示（ADR-knowledge-001 AC2 旧措辞） | 不在本次范围，另行裁决（未改） |

验证：主仓 `python3 -m unittest discover -s compiler/tests` → **309 tests OK**（改稿后）。

## 收口状态

- `docs/architecture/knowledge-e2e-predicates.md` §12 已补齐 **KG4 专属反例**；deferral 文字项在 master 侧闭合。
- ⚠️ change 分支 `openspec/knowledge-qa-e2e` 基于 `50a04f4`（不含本提交）⇒ 需 builder 把 master 合入该分支并更新 `design.md` §5 deferral 状态，随后 verifier 复验才能在工作树看到新 §12。
