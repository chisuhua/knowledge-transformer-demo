# compiler-prompt-layer · 架构审稿记录（critic）

- change: `compiler-prompt-layer`
- 审稿对象：worktree `.rddf/wt/compiler-prompt-layer`（分支 `openspec/compiler-prompt-layer`）
- 基线：`96773b0`；第 1 轮提交 `451fdd2`（amend 后 `d010368`）
- 预算：2 轮（第 1 轮 + BLOCKER 闭合复审 1 轮，已用满）

## 第 1 轮（profile: plan, build）

- **结论**：plan 档 `APPROVE_WITH_CONDITIONS`；build 档 `REJECT`（`mergeable: no`, `scope_exceeded: false`）。
- **BLOCKER（1 条，build 档）**：
  - `compiler/tests/test_prompt_manifest.py:232-234, 349-361`：design 域包 `compiler/domains/design/prompts/versions.lock.json` 只做了等式链断言，未把 `lockfile_history_violations` 接线到真实域包（只在合成仓库单测）⇒ ADR-compiler-001 AC7「模板改一字节 + 同批改 manifest/lockfile 的 hash ⇒ 红」在真实域包上不成立。
- **SHOULD_FIX / NITS**：`canonical.py` 未入 `renderer_hash` material；`resolve_scenario*` 无根守卫 / `design.md` 入口指称不一致；解析不校验绑定键；`RunOptions.prompt` 标 `object` + 鸭子取字段；`context_rendered` payload 缺 `allowlist`；`live_e2e_test.py` 的 `model_called` 缺 `prompt_ref`/`prompt_source`；共享 D1 模板改动无守卫载体；K2 定界碰撞未覆盖 D1/D2 模板；若干 NITS。

## 返工（第 1 轮 → 第 2 轮，commit `d010368`）

1. **BLOCKER 闭合**：`test_prompt_manifest.py::DesignDomainPackageTest.test_domain_lock_history_additive_only` 把 `lockfile_history_violations(ROOT, "compiler/domains/design/prompts/versions.lock.json") == []` 接到真实域包。
   - 红样本实测：临时篡改该 lockfile `design-specifier-draft@1` 哈希 → 该测试 FAILED（violations `['451fdd21ab:design-specifier-draft@1']`）；`git checkout` 恢复后绿。
2. **同轮收掉的 SHOULD_FIX**：
   - `canonical.py` 字节并入 `renderer_hash` material（`canonical_source_sha256`）；重算 `renderer_hash = sha256:8d4aafdc…`，同步 kernel `manifest.json` / `versions.lock.json`；新增 `test_kernel_canonical_source_change_without_version_bump_is_red`。
   - `runner.py`：`prompt: PromptCall | None`，非 `PromptCall` 抛 `PromptError`；解析后校验绑定键 `(domain, stage, role, variant)` 与 entry 一致（`test_prompt_runner.py` 补两条）。
   - `live_e2e_test.py`：`_render_fixture` 返回 `RenderResult`；live 链路 `model_called` 补 `prompt_ref`/`prompt_source`/`prompt_hash`。
   - `test_prompt_manifest.py`：补「共享 D1 模板被改、仅升一个引用方 ⇒ 仍红」守卫用例。
   - `design.md` 同步：`renderer_hash` material、`render_prompt` 的 `block_texts` 入参、`resolve_scenario*` 显式路径两层契约（`load_runtime_manifest` 为运行时入口）、runner 校验项。
3. **提交形态**：因 `renderer.py` 字节变更必须重算 `renderer_hash`，且 kernel lockfile 历史基线只允许新增键，对未合并的 feature 分支提交做 `git commit --amend`（`451fdd2` → `d010368`），保持 lockfile 单一提交历史。

## 第 2 轮（复审，`review_profile`: 继承第 1 轮 plan, build）

- **结论**：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: false`。
- **上一轮 BLOCKER**：已闭合（真实域包历史基线已接线；新 diff 未引入新 BLOCKER）。
- **结转记录（不返工）**：
  - `design.md:16/:238` 仍写「`renderer_hash` 覆盖 `renderer.py` 源码字节」，未提及新增的 `canonical_source_sha256`（§2.4 已更新）。
  - 历史基线守卫在 lockfile 未被 git 跟踪 / 浅克隆场景下会静默退化为空判定（建议补「至少一个历史提交」断言）。
  - `.rddf/plans/compiler-prompt-layer.md` 的 `compute_renderer_hash` 签名缺 `canonical_bytes`、Task 7 用例表缺域锁历史基线接线（主仓副本与实现漂移；worktree 侧 checkbox 已回填）。
  - `context_rendered` payload 与 patch 协议 §4 示例（`allowlist` 字段）差异 → 归 `compiler-prompt-domain-rollout` / 协议对齐。
  - AC8「运行时解析入口」二义已由 `design.md` 两层契约表述闭合（`resolve_scenario*` 低层显式路径；`load_runtime_manifest` 为根检查运行时入口）。
  - NITS：机制真源 `docs/architecture/prompt-artifact-layer.md:55` material 描述粒度差；两条 renderer 源码守卫用例语义部分重叠。

## 验证证据（worktree 内，commit `d010368`）

- `python3 -m unittest discover -s tests`（cwd=`compiler`）→ 234 tests OK（基线 229 + 5 新增；无 skip）。
- `workflow-transformer/design/tests` 111 OK；`plan/tests` 21 OK；`exec/tests` 16 OK。
- `sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。
- `test_prompt_manifest.py::DesignDomainPackageTest.test_domain_lock_history_additive_only` 红样本实测后恢复绿。
