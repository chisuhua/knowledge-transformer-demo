"""落地顺序守卫：把「流程约定」变成**可执行断言**。

真源：`.rddf/roadmap.md` 的「落地顺序」段 + `docs/adr/ADR-design-012-data-ownership.md` §5
      + `docs/adr/ADR-design-003-projector.md` AC3 / AC7 / AC7′。

断言对象 = **提交序列与提交 diff**（`git log` / `git diff-tree`），**不是** ADR 文本
（ADR 文本是判据的**出处**，不是判据本身）。

硬约束（**只有这三条**）：

  ① 012 的 change  **早于**  change 0    （ADR-010 AC1(b)：change 0 的 diff 不得含第三维补齐）
  ② change A      **早于**  change 0    （ADR-003 AC7 / AC7′：载体落地前后的两种状态）
  ③ change 0      **早于**  重投影提交   （ADR-003 AC3：载体落地前投影整次中止 ⇒ 重投影写不出产物）

⚠️ **012 与 change A 之间的相对次序不是硬约束**（没有任何 AC 约束它）⇒ 本守卫**不断言**
二者先后 —— 把惯例当硬约束会让守卫在正确实现上误红。

落地步骤靠**路径签名**识别（**不靠提交信息文本**：提交信息可被随意改写）：

  012      = 首次 **新增** `compiler/fixtures/SHA256SUMS` 的提交
  change A = 首次 **修改** `workflow-transformer/design/{project,validate,check_artifacts}.py` 的提交
  change 0 = 首次 **修改** 五份主夹具 `graph.json` 的提交（**排除** 012 那个提交）
  重投影   = 首次 **修改** `workflow-transformer/design/*/artifacts/*.json` 的提交

⚠️ **防「空集判据恒真」**：步骤尚未落地 ⇒ 对应断言**跳过**（**不算通过**）。
但**前缀性质恒被检查** —— 若后一组的步骤已落地而前一组的步骤未落地 ⇒ **判红**。
⇒ 因此本守卫从第一天起就不是空转：它现在就约束「已落地的那个提交」，并随每一步落地收紧。

用法：``python3 -m unittest discover -s compiler/tests``
"""
import os
import re
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]

CASES = ("sample", "case", "case2", "case3", "case4")
MAIN_GRAPHS = [f"workflow-transformer/design/{c}/graph.json" for c in CASES]
PLAN_FIXTURES = ["workflow-transformer/plan/case2/plan.json", "workflow-transformer/plan/case4/plan.json"]
PROJ_FILES = ["workflow-transformer/design/project.py",
              "workflow-transformer/design/validate.py",
              "workflow-transformer/design/check_artifacts.py"]
SCHEMA = "workflow-transformer/design/schema/graph.schema.json"
MANIFEST = "compiler/fixtures/SHA256SUMS"
ARTIFACT_DIR = "workflow-transformer/design"

# ADR-011 AC8 第 2 条（2026-12-22 修订）：`U` = 候选全集（`C^` 中已跟踪且匹配
# 这两个 glob 的路径集；`git ls-files` 的 HEAD 口径只是当前态），**不写死数字**。
# 关闭提交路径集是机判变化子集 `E`（`U` 中 `C^` 字节 ≠ `fresh_C` 者），不是 `U` 全集。
DELIVERY_GLOBS = ("workflow-transformer/design/*/artifacts/*.json",
                  "workflow-transformer/design/*/handoff.json")
# ADR-011 AC8 第 1 条的固定注入串
FIXED_CLOCK = "1970-01-01T00:00:00Z"

# Historical one-off audit record (BL-21), not a general exemption mechanism.
# 事实：f5ede24（2026-12-22 交付包刷新）同提交内顺带下架了一个已实现 improvement
#       ⇒ E 之外恰多出该治理面路径；E 无漏刷、状态全 M（git show --name-status 实证）。
# 处置：只豁免该 sha 的该 extra 路径；不豁免 missing / status!=M / 其它 extra / 其它提交。
# 键为**完整 40 位 sha**，以 `git rev-parse --verify f5ede24^{commit}` 核对（短 sha 对照：f5ede24）。
# ⚠️ 禁止前缀 / 消息 / 路径类别匹配；⚠️ 新增条目须走 planner 决策（roadmap BL-21）。
# ⚠️ 若历史重写（rebase/squash）导致 sha 变化 ⇒ 豁免失效、测试复红属**预期 fail-closed**；
#    处置只能是「重新核对新 sha 后走 planner 决策更新」或「确认新历史已无该 extra」。
HISTORICAL_CLOSING_COMMIT_EXTRA_PATH_ALLOWLIST = {
    "f5ede24dabb8d979aeec838267737ad550da5eb8": {".rddf/improvement-suggestions.md"},
}

# 012 那个提交的冻结路径集（D5 / D9 的机器可判版本）
FROZEN_012 = sorted([
    SCHEMA, MANIFEST,
    "compiler/tests/test_data_ownership.py",
    "compiler/tests/test_single_impl.py",
    *MAIN_GRAPHS,
    "workflow-transformer/design/sample/graph-broken.json",
    "workflow-transformer/design/sample/graph-pregate.json",
    "workflow-transformer/design/case/graph-nodegate.json",
    *PLAN_FIXTURES,
])

# 计划分组：同一组内无先后；后一组落地 ⇒ 前一组必须全部落地
GROUPS = [["012", "A"], ["0"], ["reproj"]]
CONSTRAINTS = [("012", "0"), ("A", "0"), ("0", "reproj")]

# change 0 的**冻结路径集**（ADR-010 第 5 版 AC1(b)：判定是**相等**而非子集 ⇒ 额外路径即红）
FROZEN_0 = sorted([*MAIN_GRAPHS, *PLAN_FIXTURES, MANIFEST])


# ---------------------------------------------------------------- git 访问
def git(*args):
    # core.quotePath=false：否则非 ASCII 路径被八进制转义并加引号 ⇒ 与 FROZEN_* 的字面
    # 路径永不相等 ⇒ 「路径集相等」判定会对中文文件名**恒判混入**（2026-12-14 实测）。
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout


_CACHE = {}


def commit_list():
    """按时间正序（最老 → 最新）的提交 sha。"""
    if "commits" not in _CACHE:
        _CACHE["commits"] = [s for s in git("log", "--reverse", "--format=%H").split() if s]
    return _CACHE["commits"]


def commit_paths(sha):
    """{路径: 状态}；`--root` 让首个提交也能取到（根提交没有父）。"""
    if sha not in _CACHE:
        out = git("diff-tree", "--no-commit-id", "--name-status", "-r", "--root", sha)
        paths = {}
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                paths[parts[-1]] = parts[0]
        _CACHE[sha] = paths
    return _CACHE[sha]


def added_lines(sha, paths=None):
    """该提交**新增**的行（不含上下文行）——用于「diff 里不得出现某关键字」。

    `paths` 限定扫描范围：判据针对**目标文件**（投影器 / 夹具），不针对守卫自身的
    源码 —— 否则守卫里写了 `forbid_text="data_ownership"` 就会把自己判红。
    """
    key = ("added", sha, tuple(paths) if paths else None)
    if key not in _CACHE:
        args = ["show", "--format=", "--unified=0", sha]
        if paths:
            args += ["--", *paths]
        out = git(*args)
        _CACHE[key] = [l[1:] for l in out.splitlines()
                       if l.startswith("+") and not l.startswith("+++")]
    return _CACHE[key]


def first_commit(paths, statuses, exclude=()):
    """首个**触碰** `paths` 且状态属于 `statuses` 的提交；没有则 None。"""
    for sha in commit_list():
        if sha in exclude:
            continue
        got = commit_paths(sha)
        if any(got.get(p) in statuses for p in paths):
            return sha
    return None


def is_artifact_path(path):
    return path.startswith(f"{ARTIFACT_DIR}/") and "/artifacts/" in path


def is_handoff_path(path):
    return path.startswith(f"{ARTIFACT_DIR}/") and path.endswith("/handoff.json")


def is_delivery_path(path):
    """交付包路径：`artifacts/*.json` **或** `handoff.json`。

    ⚠️ 候选全集 `U` **含** `handoff.json`（当前 60 份 = 55 artifacts + 5 handoff；
    关闭提交路径集是机判变化子集 `E` ⊂ `U`，见 `delivery_change_set`）。
    ⚠️ 既有 `is_artifact_path` **只**认 artifacts ⇒ 「只刷 handoff 的提交」会绕过识别器
    ⇒ 交付包路径集**自建**在此，不复用 artifacts 口径。
    """
    return is_artifact_path(path) or is_handoff_path(path)


def delivery_paths():
    """`git ls-files` 的交付包路径全集（HEAD 态；glob 全集，不写死数字）。"""
    out = git("ls-files", *DELIVERY_GLOBS)
    return [p for p in out.splitlines() if p]


def delivery_paths_at(ref):
    """`ref` 时刻的已跟踪交付包路径集（= ADR-011 AC8 第 2 条的 `U` 的取法，glob 全集）。

    ⚠️ `U` 取的是**候选关闭提交 `C` 的父提交 `C^`** 的已跟踪路径集，不是 HEAD 态：
    新案例的产物在其引入提交入库，关闭提交只改**已入库**的产物。
    """
    out = git("ls-tree", "-r", "--name-only", ref)
    return [p for p in out.splitlines() if is_delivery_path(p)]


def delivery_modifying_commits():
    """**所有**修改（M / R）交付包路径的提交（时间正序）。

    ⚠️ 这是「候选关闭提交」的定位口径：**不得**只看仓库史上首个交付包修改提交
    （ADR-011 AC8 第 2 条「落地断言同步」①：按 stale 窗口定位候选关闭提交 `C`）。
    """
    out = []
    for sha in commit_list():
        paths = commit_paths(sha)
        if any(is_delivery_path(p) and paths[p] in ("M", "R") for p in paths):
            out.append(sha)
    return out


def blob_bytes(ref, path):
    """读 `ref` 里 `path` 的原始字节（`git show` 只读，不动工作树）。"""
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT,
                          check=True, capture_output=True).stdout


def delivery_change_set(u_paths, parent_bytes, fresh_bytes):
    """ADR-011 AC8 第 2 条的**机判变化子集 `E`**：

    `E` = `U` 中「其 `C^` 版本字节 ≠ `fresh_C[p]`」者。
    ⚠️ 不得以 `C` 自身的 diff 反推 `E`（否则期望集与实际集恒等，漏刷不可见）。
    """
    return {p for p in u_paths if parent_bytes.get(p) != fresh_bytes.get(p)}


def commits_touching(paths, statuses=("M", "R", "A")):
    """所有**触碰** `paths` 且状态属于 `statuses` 的提交（按时间正序）。"""
    out = []
    for sha in commit_list():
        got = commit_paths(sha)
        if any(got.get(p) in statuses for p in paths):
            out.append(sha)
    return out


def identify_steps():
    """{步骤名: sha 或 None}。

    ⚠️ **change A 是多提交的**（C1…C7 逐 Task 提交）⇒ 不能只认「首个改 `project.py`
    的提交」，否则后续提交的 path-set 约束会被静默漏检。`A_ALL` 保存**全部**提交，
    排序判据取**最后一个**（change A 完成于最后一次 `project.py` 改动）。
    """
    step_012 = first_commit([MANIFEST], {"A"})
    a_commits = commits_touching(PROJ_FILES, {"M", "R"})
    step_0 = first_commit(MAIN_GRAPHS, {"M", "R"}, exclude=(step_012,) if step_012 else ())
    step_reproj = None
    for sha in commit_list():
        paths = commit_paths(sha)
        if any(is_delivery_path(p) and paths[p] in ("M", "R") for p in paths):
            step_reproj = sha
            break
    # change 0 的**提交窗口** = 从首个改主夹具的提交起、到关闭提交之前（不含）。
    # ⚠️ 不能写成「所有触碰主夹具的提交」：`b274e5a` 那类**创建**提交（状态 A）与
    # 012 之前的历史提交会被一并扫进来 ⇒ 判据在 change 0 未落地时就会误红。
    step_0_all = []
    if step_0 is not None:
        order = commit_list()
        start = order.index(step_0)
        rp = order.index(step_reproj) if step_reproj in order else None
        # ⚠️ 右界必须**严格晚于**左界：若关闭提交反常地早于 change 0（顺序被打破），
        # 取 end=len 而不是 end=rp —— 否则窗口为空 ⇒ 内容判据静默 skip，把该红的东西判成不可判定。
        # （顺序违规本身另有 order_violations 兜住，但内容判据不得因此闭口。）
        end = rp if (rp is not None and rp > start) else len(order)
        step_0_all = order[start:end]      # 窗口内**全部**提交，不只改图的那些
    # 顺序锚点「A」= **change 0 落地之前**的最后一个 change A 提交（历史完成点）。
    # ⚠️ 不能直接用 `a_commits[-1]`：change 0 之后任何**碰过 PROJ_FILES** 的提交都会
    # 被追溯认成 change A（实测：后续 change 改 `validate.py` ⇒ 「A 必须早于 0」误红）。
    # 内容 / 路径集判据仍用完整的 `A_ALL`（不缩窄），只有**顺序锚点**按历史窗口取。
    step_a = a_commits[-1] if a_commits else None
    if step_0 is not None and step_0 in commit_list():
        order_all = commit_list()
        before = [c for c in a_commits if order_all.index(c) < order_all.index(step_0)]
        step_a = before[-1] if before else None
    return {"012": step_012, "A": step_a,
            "A_ALL": a_commits, "0": step_0, "0_ALL": step_0_all, "reproj": step_reproj}


# ---------------------------------------------------------------- 交付包新鲜度判定（ADR-011 AC8）
def closing_commit_violations(paths, expected_set):
    """关闭提交判据（ADR-011 AC8 第 2 条，2026-12-22 修订）：

    `git diff-tree` 的**全路径集**必须**恰为**机判变化集 `E`（`expected_set`）、状态全为 `M`。
    - `E` 内缺失 ⇒ 漏刷；`E` 之外多出（含未变交付包文件 / 非交付包路径）⇒ 多刷或混入。
    - 旧口径「路径集 == `U` glob 全集」已废止：`E = ∅` 时**不产生**关闭提交。

    BL-21（一次性历史特例，不改本判据语义）：f5ede24 的 E 外 extra 恰为
    `.rddf/improvement-suggestions.md`（治理面路径，已核对）。仅在调用层
    （`closing_commit_violations_for_commit`）对该完整 sha 精确剔除该 extra；
    不豁免 missing / status!=M / 其它 extra / 其它提交；sha 重写 ⇒ fail-closed。
    名单见 `HISTORICAL_CLOSING_COMMIT_EXTRA_PATH_ALLOWLIST`（变更须走 planner 决策）。
    """
    out = []
    got = set(paths)
    exp = set(expected_set)
    missing = sorted(exp - got)
    extra = sorted(got - exp)
    if missing:
        out.append(f"漏刷 E 内 {len(missing)} 个（例：{missing[:3]}）")
    if extra:
        out.append(f"多出 {len(extra)} 个（不在 E / 未变 / 非交付包，例：{extra[:3]}）")
    bad = {p: paths[p] for p in got if paths[p] != "M"}
    if bad:
        out.append(f"状态非 M（例：{list(bad.items())[:2]}）")
    return out


def closing_commit_extra_allowlist_for(sha, allowlist=None):
    """BL-21：仅当 sha **完整精确相等**命中时返回允许的 extra 路径集，否则返回空集。

    这是**调用层**的历史特例入口（不是通用判据）；`closing_commit_violations` 语义不变。
    """
    if allowlist is None:
        allowlist = HISTORICAL_CLOSING_COMMIT_EXTRA_PATH_ALLOWLIST
    return set(allowlist.get(sha, ()))


def closing_commit_violations_for_commit(sha, paths, expected_set, allowlist=None):
    """关闭提交判据（调用层）：对**精确命中的历史 sha** 仅从 extra 比较中剔除已核对路径。

    - `closing_commit_violations(paths, expected_set)` 的语义**不变**（全路径集恰为 E、状态全 M）。
    - 仅剔除「在 allowlist 中 且 不在 E 中」的 extra 路径；**missing / status!=M 一律不豁免**。
    - allowlist 为空 / sha 不命中 ⇒ 与直接调用 `closing_commit_violations` 完全一致。
    """
    allowed_extra = closing_commit_extra_allowlist_for(sha, allowlist=allowlist)
    exp = set(expected_set)
    # 只剔除“允许的 extra”；不触碰 E 内路径，也不触碰 status 判定。
    filtered = {p: s for p, s in paths.items() if not (p in allowed_extra and p not in exp)}
    return closing_commit_violations(filtered, exp)


def head_freshness_violations(u_paths, head_bytes, fresh_head, produced, errors=()):
    """HEAD 重投影判据（ADR-011 AC8 第 2 条「零变化分支」/ 第 1 条内容判据）：

    `HEAD` 中 `U` 内每份已提交文件均须逐字节等于 `fresh_HEAD`；
    投影入口失败、未产出、输出缺失或任一字节不等**均判红**（不得以「无变化」跳过）。
    """
    out = []
    if errors:
        out.append(f"重投影入口失败（例：{list(errors)[:2]}）")
    if not produced:
        out.append("重投影未产出任何 artifact（fail-closed）")
    u = set(u_paths)
    missing = sorted(u - set(fresh_head))
    if missing:
        out.append(f"重投影输出未覆盖 U，缺 {len(missing)} 份（例：{missing[:3]}）")
    bad = [p for p in sorted(u & set(fresh_head)) if head_bytes.get(p) != fresh_head[p]]
    if bad:
        out.append(f"HEAD 字节与重投影不一致：{len(bad)} 份（例：{bad[:3]}）")
    return out


def missing_closing_commit_violations(steps):
    """存在性：change 0 已落地 ⇒ 关闭提交必须存在（否则「步骤消失」无判据）。"""
    if steps.get("0") is not None and steps.get("reproj") is None:
        return ["change 0 已落地，但关闭提交不存在 ⇒ stale 窗口未关闭"]
    return []


def projected_delivery_bytes(work_root, clock):
    """在 `work_root`（含 `workflow-transformer/design/…` 的一份树副本）上跑终态投影，
    返回 **(是否产出, {仓库相对路径: bytes}, [错误])**。

    两个入口都跑（ADR-011 AC8 第 1 / 2 条）：`project.py` 产 artifacts，`handoff.py` 产 handoff.json；
    **两个入口均须成功**（ADR-011 AC8 第 2 条「机判定义」：否则判红）⇒ 非零退出码记入 errors。
    `produced=False` = 投影**未产出任何 artifact**（fail-closed，例如载体未落地）。
    """
    design_root = os.path.join(work_root, "workflow-transformer", "design")
    env = dict(os.environ, PROJECT_CLOCK=clock, PYTHONDONTWRITEBYTECODE="1")
    errors = []
    for case in CASES:
        graph = os.path.join(design_root, case, "graph.json")
        for script in ("project.py", "handoff.py"):
            proc = subprocess.run([sys.executable, os.path.join(design_root, script), graph],
                                  env=env, capture_output=True, text=True)
            if proc.returncode != 0:
                errors.append(f"{case}:{script} rc={proc.returncode}: "
                              f"{(proc.stderr or proc.stdout).strip()[:200]}")
    out = {}
    for dirpath, _, files in os.walk(design_root):
        for fn in files:
            if not fn.endswith(".json"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, work_root)
            if is_delivery_path(rel):
                out[rel] = pathlib.Path(full).read_bytes()
    produced = any(is_artifact_path(p) for p in out)
    return produced, out, errors


def projection_output_at(ref, clock):
    """取 `ref`（提交 sha 或 `HEAD`）的 design/ 树，跑终态投影，
    返回 (是否产出, {路径: bytes}, [错误])。"""
    with tempfile.TemporaryDirectory() as tmp:
        archive = os.path.join(tmp, "a.tar")
        subprocess.run(["git", "archive", "--format=tar", "-o", archive, ref,
                        "workflow-transformer/design"],
                       cwd=ROOT, check=True, capture_output=True)
        import tarfile
        with tarfile.open(archive) as tf:
            try:
                tf.extractall(tmp, filter="data")
            except TypeError:              # Python < 3.12
                tf.extractall(tmp)
        return projected_delivery_bytes(tmp, clock)


# ---------------------------------------------------------------- 纯判定函数（可被合成数据驱动 ⇒ 能自证「能红」）
def order_violations(pos, constraints):
    """pos: {步骤名: 序号或 None}。返回违反硬约束的说明列表。"""
    out = []
    for early, late in constraints:
        p1, p2 = pos.get(early), pos.get(late)
        if p1 is None or p2 is None:
            continue          # 未落地 ⇒ 跳过（不算通过）
        if p1 >= p2:
            out.append(f"{early}(#{p1}) 必须早于 {late}(#{p2})")
    return out


def prefix_violations(pos, groups):
    """前缀性质：后一组落地 ⇒ 前一组必须全部落地。"""
    out = []
    for i, group in enumerate(groups):
        landed = [n for n in group if pos.get(n) is not None]
        if not landed:
            continue
        for prev in groups[:i]:
            missing = [n for n in prev if pos.get(n) is None]
            if missing:
                out.append(f"步骤 {landed} 已落地，但前置 {missing} 未落地")
    return out


def path_set_violations(paths, must_contain=(), must_not_contain=(), forbid_text=None, text=""):
    """提交路径集判定。`forbid_text` = 新增行里不得出现的关键字。"""
    out = []
    for p in must_contain:
        if p not in paths:
            out.append(f"缺 {p}")
    for p in must_not_contain:
        if p in paths:
            out.append(f"不该出现 {p}")
    if forbid_text and any(forbid_text in line for line in text.splitlines()):
        out.append(f"新增行里出现禁用关键字 {forbid_text!r}")
    return out


def path_set_equal_violations(per_commit, frozen):
    """change 0 的**相等**语义路径集判定（`per_commit` = 各提交的 `{路径: 状态}` 列表）。

    与 `path_set_violations` 的子集语义相对：子集语义**放行任何额外路径** ⇒
    「顺手多提交一个 `docs/**`」判不出来（BL-2 的裁决要求改成本函数）。
    规则：① 每个提交的路径集 ⊆ 冻结集；② 全部提交的并集 **== 冻结集**。
    """
    out = []
    union = set()
    for i, paths in enumerate(per_commit):
        extra = sorted(set(paths) - set(frozen))
        if extra:
            out.append(f"第 {i + 1} 个提交混入冻结集之外的路径：{extra[:3]}")
        union |= set(paths)
    missing = sorted(set(frozen) - union)
    if missing:
        out.append(f"提交并集缺路径（级联未同批）：{missing[:3]}")
    return out


def change0_content_violations(old, new):
    """ADR-010 第 5 版 AC1(b) 的**解析级内容判据**（比较同一张夹具改动前后两版）。

    只允许两类变化：
      ① 新增**恰好一个** `CHOICE` 节点，其 `options[].option_id` 集合 == 该图候选 id 全集
         （偏离 **D24**：全候选入题，不做物化期过滤）；
      ② 既有 `assesses` 边上新增/改写的 `note` 键。
    其余一律红。比较口径 = **解析后的键级差分** ⇒ 键序 / 缩进 / 换行**不算**差异
    （`h(g)` 以 `sort_keys` 规范化，重格式化不改 `design_hash`）。

    ⚠️ 本函数**不复述定义 D**（那是真源 P7 + 投影器的单实现）：它判的是 D24 的
    「候选全集」形状，与识别式是两件事 ⇒ 避免出现第二份 `is_arch_choice`。
    """
    out = []
    on = {n["id"]: n for n in old.get("nodes", [])}
    nn = {n["id"]: n for n in new.get("nodes", [])}
    added, removed = sorted(set(nn) - set(on)), sorted(set(on) - set(nn))
    if removed:
        out.append(f"删了既有节点：{removed[:3]}")
    if len(added) != 1:
        out.append(f"新增节点数 = {len(added)}（应为恰好 1）：{added[:3]}")
    touched = [i for i in on if on[i] != nn.get(i)]
    if touched:
        out.append(f"既有节点内容被改动（含增删领域字段 ⇒ 第三维补齐会落在这里）：{touched[:3]}")
    if len(added) == 1:
        node = nn[added[0]]
        if node.get("type") != "CHOICE":
            out.append(f"新增节点类型 {node.get('type')!r} ≠ CHOICE")
        all_ids = {n["id"] for n in new.get("nodes", []) if n.get("type") == "OPTION"}
        got = {o.get("option_id") for o in node.get("options", [])}
        if got != all_ids:
            out.append(f"options[] ≠ 候选全集：缺 {sorted(all_ids - got)} 多 {sorted(got - all_ids)}")
        # I12⑤ 的 change-0 半边：`recommendation` / `chosen` 不得命中当前图口径的硬违反集。
        # ⚠️ 这里是**守卫侧独立导出**期望集（真源仍是 **P2c**；`design-e2e-predicates.md` §9.7 的
        # 双判定原则本就要求期望集与被判定方走不同实现路径），不是运行时的第二份判定。
        hard = {n["id"] for n in new.get("nodes", [])
                if n.get("type") == "DRIVER" and n.get("kind") == "constraint"}
        violated = {e.get("to") for e in new.get("edges", [])
                    if e.get("type") == "assesses" and e.get("impact") == "violated" and e.get("from") in hard}
        rec = (node.get("recommendation") or {}).get("option")
        if rec in violated:
            out.append(f"recommendation={rec!r} 命中硬违反候选 {sorted(violated)} ⇒ 违反 I12⑤ / P2c")
        if node.get("chosen") in violated:
            out.append(f"chosen={node.get('chosen')!r} 命中硬违反候选 {sorted(violated)} ⇒ 违反 I12⑤ / P2c")
        # I12⑥（等式）：default_if_silent 必须是 recommendation.option —— 判「∉ V_cur」是 ⑤ 的推论，
        # 抓不到「两者都合法但不相等」这个真正的漏洞。
        if node.get("default_if_silent") != rec:
            out.append(f"default_if_silent={node.get('default_if_silent')!r} != recommendation.option={rec!r} ⇒ 违反 I12⑥")
        # I12⑨：非 pending 的架构题必须有 info_snapshot_hash（否则 I14 对它不可判 ⇒ 静默 skipped）。
        if not node.get("info_snapshot_hash"):
            out.append("架构题缺 info_snapshot_hash ⇒ 违反 I12⑨（I14 将对其静默 skipped）")
        # I12⑦（主体准入）与 I12⑧（C 类形态 + 引用完整性）。作用域限**架构选型题**（值层题维持现状）。
        shs = {n["id"]: n for n in new.get("nodes", []) if n.get("type") == "SH"}
        dec, ben = node.get("decider"), node.get("beneficiary")
        for label, val in (("decider", dec), ("beneficiary", ben)):
            if val and val not in shs:
                out.append(f"{label}={val!r} 不在 SH.id 集合内 ⇒ 违反 I12⑦")
        if dec and dec in shs and shs[dec].get("can_express") is not True:
            out.append(f"decider={dec!r} 的 can_express != true ⇒ 违反 I12⑦")
        if dec and ben and dec != ben and not str(node.get("proxy_note", "")).strip():
            out.append(f"decider({dec}) != beneficiary({ben}) 且 proxy_note 为空 ⇒ 违反 I12⑦")
        # I12⑦ 子句：proxy_note 引用的每个 V-*/N-* id 必须存在、主体字段 == beneficiary，且至少引用一个。
        if dec and ben and dec != ben:
            note = str(node.get("proxy_note", ""))
            voice = {n["id"]: n for n in new.get("nodes", []) if n.get("type") == "VOICE"}
            need = {n["id"]: n for n in new.get("nodes", []) if n.get("type") == "NEED"}
            refs = re.findall(r"\b(?:V|N)-\d{3}\b", note)
            if not refs:
                out.append(f"proxy_note 未引用任何受益人的 V-*/N-* id ⇒ 违反 I12⑦")
            for ref in refs:
                if ref in voice:
                    holder = voice[ref].get("attributed_to")
                elif ref in need:
                    holder = need[ref].get("subject")
                else:
                    out.append(f"proxy_note 引用了不存在的 id {ref!r} ⇒ 违反 I12⑦")
                    continue
                if holder != ben:
                    out.append(f"proxy_note 引用的 {ref} 主体为 {holder!r} ≠ beneficiary {ben!r} ⇒ 违反 I12⑦")
        for field in ("question",):
            if not str(node.get(field, "")).strip():
                out.append(f"{field} 为空 ⇒ 违反 I12⑧")
        rec_obj = node.get("recommendation") or {}
        for field in ("reason", "flip_condition"):
            if not str(rec_obj.get(field, "")).strip():
                out.append(f"recommendation.{field} 为空 ⇒ 违反 I12⑧")
        for field, text in (("question", node.get("question", "")), ("recommendation.reason", rec_obj.get("reason", "")),
                            ("recommendation.flip_condition", rec_obj.get("flip_condition", ""))):
            if re.search(r"\{[^}]*\}", str(text)):
                out.append(f"{field} 含未解析占位符 ⇒ 违反 I12⑧")
        known = {n["id"] for n in new.get("nodes", [])}
        for field, text in (("question", node.get("question", "")), ("recommendation.reason", rec_obj.get("reason", "")),
                            ("recommendation.flip_condition", rec_obj.get("flip_condition", ""))):
            for ref in re.findall(r"\b(?:O|SH|V|N)-\d{3}\b", str(text)):
                if ref not in known:
                    out.append(f"{field} 引用不存在的 id {ref!r} ⇒ 违反 I12⑧")
    key = lambda e: (e.get("from"), e.get("to"), e.get("type"))
    oe = {key(e): e for e in old.get("edges", [])}
    ne = {key(e): e for e in new.get("edges", [])}
    if sorted(set(ne) - set(oe)):
        out.append(f"新增了边：{sorted(set(ne) - set(oe))[:3]}")
    if sorted(set(oe) - set(ne)):
        out.append(f"删除了边：{sorted(set(oe) - set(ne))[:3]}")
    for k in sorted(set(oe) & set(ne), key=str):
        diff = {kk for kk in set(oe[k]) | set(ne[k]) if oe[k].get(kk) != ne[k].get(kk)}
        if k[2] != "assesses":
            if diff:
                out.append(f"非 assesses 边被改动：{k}（键 {sorted(diff)}）")
            continue
        extra = sorted(diff - {"note"})
        if extra:
            out.append(f"assesses 边 {k} 除 note 外还有差异键：{extra}")
        if not str(ne[k].get("note", "")).strip():
            out.append(f"assesses 边 {k} 的 note 为空")
    for top in sorted(set(old) | set(new)):
        if top in ("nodes", "edges"):
            continue
        if old.get(top) != new.get(top):
            out.append(f"顶层键 {top!r} 被改动")
    return out


def plan_fixture_content_violations(old, new):
    """plan 夹具的允许差异：只有 `design_hash` 与 `critical_path.computed_from` 两个键。

    且要求二者相对基线**已变**、互相**字符串**相等（契约见 `plan/validate_plan.py`：
    `critical_path.computed_from == plan.design_hash`，是**字符串**而非列表 —— 按列表比较
    会平凡满足或恒假）。
    ⚠️「等于活图的 `h(g)`」**不**由 `plan/validate_plan.py` 判：那条比的是 `plan == 已提交的 handoff`，
    在 BL-6 窗口内必红，被 `ADR-010` AC1(b)⑤ 明文禁止当载体。真正的承载是
    `workflow-transformer/design/tests/test_cascade.py::PlanBindingTest`（用 `project.h` 的唯一实现、
    **不读 `handoff.json`**）。本守卫只判「差异只落在这两个键 + 形状对」，不另写 `h()`。
    """
    out = []
    if old.get("design_hash") == new.get("design_hash"):
        out.append("design_hash 未随源图变化")
    ocp = (old.get("critical_path") or {}).get("computed_from")
    ncp = (new.get("critical_path") or {}).get("computed_from")
    if ocp == ncp:
        out.append("critical_path.computed_from 未随源图变化")
    if not isinstance(ncp, str) or ncp != new.get("design_hash"):
        out.append(f"computed_from({ncp!r}) 与 design_hash({new.get('design_hash')!r}) 不字符串相等")
    if old.get("nodes") != new.get("nodes") or old.get("edges") != new.get("edges"):
        out.append("plan 夹具的 nodes/edges 被改动（超出级联允许范围）")
    diff = [k for k in set(old) | set(new)
            if k not in ("design_hash", "critical_path") and old.get(k) != new.get(k)]
    if diff:
        out.append(f"plan 夹具出现级联之外的差异键：{sorted(diff)[:4]}")
    return out


def show_json(ref, path):
    """读某个提交里的 JSON 文件（`git show` 只读，不动工作树）。"""
    import json as _json
    return _json.loads(git("show", f"{ref}:{path}"))


# ---------------------------------------------------------------- 守卫
class LandingOrderTest(unittest.TestCase):
    """落地顺序：硬约束 + 前缀性质。"""

    @classmethod
    def setUpClass(cls):
        cls.commits = commit_list()
        cls.steps = identify_steps()
        # 只给**标量步骤**建序号（`A_ALL` 是列表，不参与排序判据）
        cls.pos = {name: (cls.commits.index(sha) if sha else None)
                   for name, sha in cls.steps.items() if not isinstance(sha, list)}

    def test_steps_are_identified_by_path_signature(self):
        """每个已识别出的步骤都必须真的触碰它声称触碰的路径（防识别器自说自话）。"""
        for name, sha in self.steps.items():
            if isinstance(sha, list) or sha is None:
                continue
            paths = commit_paths(sha)
            if name == "012":
                self.assertIn(MANIFEST, paths, "012 的提交必须新增字节守卫清单")
            elif name == "A":
                self.assertTrue(set(paths) & set(PROJ_FILES), "change A 必须改投影/校验实现")
            elif name == "0":
                self.assertTrue(set(paths) & set(MAIN_GRAPHS), "change 0 必须改五份主夹具")
            elif name == "reproj":
                self.assertTrue(any(is_delivery_path(p) for p in paths),
                                "重投影提交必须改交付包（artifacts 或 handoff）")

    def test_hard_order_constraints_hold(self):
        self.assertEqual([], order_violations(self.pos, CONSTRAINTS))

    def test_prefix_property_holds(self):
        """后一组落地 ⇒ 前一组全部落地（这是**非空**判据：任何一步落地后本守卫立即生效）。"""
        self.assertEqual([], prefix_violations(self.pos, GROUPS))

    def test_012_and_A_order_is_not_constrained(self):
        """012 与 change A 的相对次序**没有**硬约束 —— 守卫不得把它当约束（防误红）。"""
        self.assertNotIn(("012", "A"), CONSTRAINTS)
        self.assertNotIn(("A", "012"), CONSTRAINTS)


class ChangePathSetTest(unittest.TestCase):
    """各落地 change 的**提交路径集**（diff 路径集断言）。"""

    @classmethod
    def setUpClass(cls):
        cls.steps = identify_steps()

    def test_012_frozen_path_set(self):
        """012 的提交路径集**恰为** D5 / D9 的冻结集。"""
        sha = self.steps["012"]
        if sha is None:
            self.skipTest("012 尚未落地")
        paths = commit_paths(sha)
        self.assertEqual(sorted(paths), FROZEN_012,
                         "012 的提交路径集与冻结集不符")
        self.assertNotIn("workflow-transformer/design/project.py", paths)
        self.assertFalse([p for p in paths if is_delivery_path(p)],
                         "012 不得碰交付包（artifacts 或 handoff；输出侧级联独立成提交）")

    def test_change0_path_set(self):
        """change 0 的 diff：路径集**相等** + 不含 schema / 第三维（ADR-010 第 5 版 AC1(b)）。

        ⚠️ 判定对象是 change 0 的**全部**提交，不只 `identify_steps` 认出的首个提交 ——
        首个提交干净不代表后续提交干净（roadmap BL-2 的「拆两个提交」形态正是漏洞面）。
        """
        shas = self.steps.get("0_ALL") or ([self.steps["0"]] if self.steps["0"] else [])
        if not shas:
            self.skipTest("change 0 尚未落地")
        per_commit = [commit_paths(sha) for sha in shas]
        self.assertEqual([], path_set_equal_violations(per_commit, FROZEN_0))
        for sha, paths in zip(shas, per_commit):
            # ⚠️ 不用 forbid_text：整文件重格式化会让所有行都成为新增行 ⇒ 误红；
            # 「既有节点字段差异集为空」这条内容判据已在语义上蕴含它（见 change0_content_violations）。
            self.assertEqual([], path_set_violations(paths, must_not_contain=[SCHEMA]),
                             f"{sha[:8]} 违反 change 0 的提交边界")

    def test_changeA_path_set(self):
        """change A 的**每个**提交：不含任何夹具 / 产物（零夹具改动是它的硬约束）。

        ⚠️ 逐个检查 —— change A 是 C1…C7 多提交，只查首个会漏掉后续提交。
        """
        commits = self.steps["A_ALL"]
        if not commits:
            self.skipTest("change A 尚未落地")
        for sha in commits:
            paths = commit_paths(sha)
            self.assertEqual([], path_set_violations(
                paths,
                must_not_contain=[*MAIN_GRAPHS, SCHEMA],
                forbid_text="data_ownership",
                text="\n".join(added_lines(sha, PROJ_FILES))), f"{sha[:8]} 违反 change A 的零夹具约束")
            self.assertFalse([p for p in paths if is_delivery_path(p)],
                             f"{sha[:8]}：change A 处投影整次中止（ADR-003 AC3）⇒ 不得有交付包 diff（含 handoff）")

    def test_reprojection_does_not_touch_fixtures(self):
        """重投影提交**只**刷产物，不改夹具（否则两件事的归因不可分离）。"""
        sha = self.steps["reproj"]
        if sha is None:
            self.skipTest("重投影尚未落地")
        paths = commit_paths(sha)
        self.assertFalse(set(paths) & set(MAIN_GRAPHS),
                         "重投影不得改五份主夹具")


def modifies_main_graph(sha):
    """该提交是否**修改**（非新增）了任一主夹具。

    ⚠️ 参考树的首次导入（`b274e5a`）是**新增**夹具**且**同时新增产物 —— 那不是
    「改夹具同时改产物」，不属本纪律的适用范围。
    """
    paths = commit_paths(sha)
    return any(paths.get(p) in ("M", "R") for p in MAIN_GRAPHS)


class CascadeTest(unittest.TestCase):
    """级联纪律：**输入侧同批**、**输出侧分离**。"""

    @classmethod
    def setUpClass(cls):
        cls.commits = commit_list()

    def test_input_side_cascade_is_in_the_same_commit(self):
        """任何**修改**主夹具的提交，必须**同批**重算 2 份 plan 夹具（输入侧级联）。

        依据：改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效
        ⇒ plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」。
        """
        checked = 0
        for sha in self.commits:
            if not modifies_main_graph(sha):
                continue
            paths = commit_paths(sha)
            checked += 1
            missing = [p for p in PLAN_FIXTURES if p not in paths]
            self.assertEqual([], missing,
                             f"{sha[:8]} 改了主夹具却没同批重算 plan 夹具：{missing}")
        self.assertGreater(checked, 0, "没有任何提交改过主夹具 ⇒ 判据恒真（守卫失效）")

    def test_output_side_is_separate_from_fixture_changes(self):
        """**修改**主夹具的提交**不得**同时改 artifacts（输出侧级联独立成提交）。"""
        for sha in self.commits:
            if not modifies_main_graph(sha):
                continue
            paths = commit_paths(sha)
            touched = [p for p in paths if is_delivery_path(p)]
            self.assertEqual([], touched,
                             f"{sha[:8]} 同时改了夹具与交付包（artifacts 或 handoff）⇒ 归因不可分离")


class DeliveryFreshnessTest(unittest.TestCase):
    """ADR-011 AC8（2026-12-22 修订）可执行判据：U / E 机判 + 关闭提交 + HEAD 重投影。

    口径（见 `ADR-design-011` AC8 第 2 条）：
    - `U` = 候选关闭提交 `C` 的父提交 `C^` 中已跟踪的交付包路径集（glob 全集）；
    - `E` = `U` 中「其 `C^` 版本字节 ≠ `fresh_C[p]`」者（**不得**用 `C` 自身 diff 反推）；
    - `C` 的 `diff-tree` 全路径集恰为 `E`、状态全 `M`；`E = ∅` 时**不产生**关闭提交；
    - 无新关闭提交时仍须 HEAD 重投影：`HEAD` 的 `U` 内文件逐字节等于 `fresh_HEAD`。
    """

    @classmethod
    def setUpClass(cls):
        cls.steps = identify_steps()
        cls.delivery = delivery_paths()

    def test_delivery_path_set_covers_artifacts_and_handoff(self):
        """交付包候选全集 `U` 含 artifacts **与** handoff（glob 全集，不写死数字）。"""
        self.assertTrue(any(is_artifact_path(p) for p in self.delivery))
        self.assertTrue(any(is_handoff_path(p) for p in self.delivery),
                        "交付包路径集不含 handoff.json ⇒ 「只刷 handoff」会绕过识别器")
        self.assertEqual(len(self.delivery), len(set(self.delivery)))
        self.assertGreaterEqual(len(self.delivery), 1)

    def test_closing_commit_must_exist_once_change0_landed(self):
        """存在性：change 0 已落地 ⇒ 关闭提交必须存在（否则「步骤消失」无判据）。"""
        self.assertEqual([], missing_closing_commit_violations(self.steps))

    def test_every_delivery_commit_has_exact_machine_change_set(self):
        """按 stale 窗口逐个定位候选关闭提交（**不只**历史首个交付包修改提交）：
        `U`/`E` 机判 + `diff-tree` 全路径集恰为 `E` 且状态全 `M`。"""
        candidates = delivery_modifying_commits()
        self.assertTrue(candidates, "没有任何修改交付包的提交 ⇒ 判据空转（识别器坏了）")
        for sha in candidates:
            self._validate_closing_commit(sha)

    def _validate_closing_commit(self, sha):
        parent = f"{sha}^"
        u_paths = delivery_paths_at(parent)
        self.assertTrue(u_paths, f"{sha[:8]}：C^ 无已跟踪交付包路径（U 为空）")
        produced, fresh, errors = projection_output_at(sha, FIXED_CLOCK)
        self.assertEqual([], errors, f"{sha[:8]} 投影入口失败：{errors}")
        self.assertTrue(produced, f"{sha[:8]} 重投影未产出 artifact ⇒ 不可能由投影产生")
        missing = sorted(set(u_paths) - set(fresh))
        self.assertEqual([], missing, f"{sha[:8]} 重投影输出未覆盖 U：{missing[:3]}")
        parent_bytes = {p: blob_bytes(parent, p) for p in u_paths}
        e_set = delivery_change_set(u_paths, parent_bytes, fresh)
        # BL-21：仅对精确命中的历史 sha 在调用层剔除已核对 extra；判据本身不变。
        self.assertEqual([], closing_commit_violations_for_commit(sha, commit_paths(sha), e_set),
                         f"{sha[:8]} 关闭提交 diff-tree 路径集 != 机判变化集 E")

    def test_head_matches_reprojection(self):
        """HEAD 内容判据（对零变化分支同样适用）：`U` 内每份已提交文件逐字节等于 `fresh_HEAD`。"""
        u_paths = delivery_paths_at("HEAD")
        self.assertTrue(u_paths, "HEAD 无交付包路径 ⇒ U 为空")
        produced, fresh, errors = projection_output_at("HEAD", FIXED_CLOCK)
        head_bytes = {p: blob_bytes("HEAD", p) for p in u_paths}
        self.assertEqual([], head_freshness_violations(u_paths, head_bytes, fresh, produced, errors))


class DeliveryCheckerSelfTest(unittest.TestCase):
    """反例自检：交付包的三项判据**必须能红**（否则守卫是空的）。"""

    def test_empty_commit_is_rejected(self):
        """空提交（不碰任何交付包路径）不得被当作关闭提交。"""
        self.assertTrue(closing_commit_violations({}, ["a", "b"]))

    def test_partial_refresh_is_rejected(self):
        """只刷子集 ⇒ 判红（不得「刷一部分也算刷新」）。"""
        paths = {"workflow-transformer/design/sample/artifacts/adr.json": "M"}
        self.assertTrue(closing_commit_violations(paths, ["workflow-transformer/design/sample/artifacts/adr.json",
                                                          "workflow-transformer/design/sample/handoff.json"]))

    def test_non_modified_status_is_rejected(self):
        """状态非 `M`（如新增）⇒ 判红。"""
        paths = {"workflow-transformer/design/sample/artifacts/adr.json": "A"}
        self.assertTrue(closing_commit_violations(paths, ["workflow-transformer/design/sample/artifacts/adr.json"]))

    def test_mixed_with_fixture_change_is_rejected(self):
        """混入夹具 / 代码改动 ⇒ 判红（关闭提交必须独立）。"""
        paths = {"workflow-transformer/design/sample/artifacts/adr.json": "M",
                 "workflow-transformer/design/sample/graph.json": "M"}
        self.assertTrue(closing_commit_violations(paths, ["workflow-transformer/design/sample/artifacts/adr.json"]))

    def test_step_disappearance_is_rejected(self):
        """change 0 已落地而关闭提交缺失 ⇒ 判红（「步骤消失」）。"""
        self.assertTrue(missing_closing_commit_violations({"0": "sha0", "reproj": None}))
        self.assertEqual([], missing_closing_commit_violations({"0": None, "reproj": None}))

    def test_change_set_is_machine_derived_from_parent_and_fresh(self):
        """`E` = U 中 C^ 字节 != fresh_C 者（字节未变的 handoff 不入 E —— 新口径核心）。"""
        u = ["a", "h"]
        parent = {"a": b"old", "h": b"same"}
        fresh = {"a": b"new", "h": b"same"}
        self.assertEqual({"a"}, delivery_change_set(u, parent, fresh))

    def test_true_zero_change_and_reverted_window_is_accepted(self):
        """真实零变化（含窗口内变化后回退）：C^ 与 fresh 相等 ⇒ E=∅；HEAD 重投影一致 ⇒ 通过。"""
        u = ["a", "h"]
        parent = {"a": b"v1", "h": b"same"}
        fresh = {"a": b"v1", "h": b"same"}   # 窗口内曾变 v2 又回退到 v1 ⇒ 净变化为空
        e = delivery_change_set(u, parent, fresh)
        self.assertEqual(set(), e)
        self.assertEqual([], closing_commit_violations({}, e), "E=∅ 时不得产关闭提交")
        self.assertTrue(closing_commit_violations({"a": "M"}, e),
                        "E=∅ 时若仍产生关闭提交 ⇒ 必须判红")
        self.assertEqual([], head_freshness_violations(u, fresh, fresh, True))

    def test_false_zero_change_claim_is_rejected_by_head_reprojection(self):
        """谎称零变化：E=∅ 但 HEAD 字节 != fresh_HEAD ⇒ 必须判红（不得跳过 HEAD 校验）。"""
        u = ["a", "h"]
        fresh = {"a": b"v1", "h": b"same"}
        head_stale = {"a": b"v0", "h": b"same"}
        self.assertTrue(head_freshness_violations(u, head_stale, fresh, True))

    def test_head_reprojection_failure_or_missing_output_is_rejected(self):
        """投影入口失败 / 未产出 / 输出缺失 ⇒ 均判红（零变化分支同样适用）。"""
        u = ["a"]
        self.assertTrue(head_freshness_violations(u, {"a": b"x"}, {"a": b"x"}, False))
        self.assertTrue(head_freshness_violations(u, {"a": b"x"}, {}, True))
        self.assertTrue(head_freshness_violations(u, {"a": b"x"}, {"a": b"x"}, True, errors=["x"]))

    def test_over_refreshing_an_unchanged_file_is_rejected(self):
        """多刷未变文件（不在 E 内）：关闭提交路径集多出 ⇒ 判红。"""
        self.assertTrue(closing_commit_violations({"a": "M", "h": "M"}, {"a"}))

    def test_missing_an_e_member_is_rejected(self):
        """漏刷 E 内文件：关闭提交路径集缺 E 成员 ⇒ 判红。"""
        viol = closing_commit_violations({"a": "M"}, {"a", "h"})
        self.assertTrue(any("漏刷 E" in v for v in viol), viol)

    # ---------------------------------------------------------------- BL-21（AC3/AC4/AC5/AC7）
    # Historical one-off audit record (BL-21), not a general exemption mechanism.

    _BL21_SHA = "f5ede24dabb8d979aeec838267737ad550da5eb8"
    _BL21_PATH = ".rddf/improvement-suggestions.md"

    def test_bl21_allowlist_mechanical_constraints(self):
        """AC4：白名单机械约束（防泛化）——恰好 1 条 / 完整 sha / 非交付包路径 / 精确匹配。"""
        allow = HISTORICAL_CLOSING_COMMIT_EXTRA_PATH_ALLOWLIST
        self.assertEqual({self._BL21_SHA}, set(allow.keys()),
                         "BL-21 白名单必须恰好 1 条且键为 f5ede24 的完整 sha")
        self.assertEqual(40, len(self._BL21_SHA))
        self.assertRegex(self._BL21_SHA, r"^[0-9a-f]{40}$")
        self.assertEqual({self._BL21_PATH}, allow[self._BL21_SHA])
        for sha, paths in allow.items():
            self.assertIsInstance(paths, (set, frozenset))
            for path in paths:
                self.assertFalse(is_delivery_path(path),
                                 f"豁免路径不得是交付包路径：{sha} -> {path}")
        # 精确匹配：短 sha / 前缀 / 其它 sha 均不得命中。
        self.assertEqual(set(), closing_commit_extra_allowlist_for("f5ede24"))
        self.assertEqual(set(), closing_commit_extra_allowlist_for(self._BL21_SHA[:12]))
        self.assertEqual(set(), closing_commit_extra_allowlist_for("0" * 40))
        self.assertEqual({self._BL21_PATH},
                         closing_commit_extra_allowlist_for(self._BL21_SHA))

    def test_bl21_counterexample_a_non_matching_sha_same_extra_still_rejected(self):
        """AC3-a：名单外提交出现同样 extra ⇒ 判红（不得扩大到其它提交）。"""
        paths = {"a": "M", self._BL21_PATH: "M"}
        viol = closing_commit_violations_for_commit("0" * 40, paths, {"a"})
        self.assertTrue(any("多出" in v for v in viol), viol)
        # 显式空白名单同样判红（行为与现状一致）。
        viol2 = closing_commit_violations_for_commit(self._BL21_SHA, paths, {"a"}, allowlist={})
        self.assertTrue(any("多出" in v for v in viol2), viol2)

    def test_bl21_counterexample_b_matching_sha_but_missing_still_rejected(self):
        """AC3-b：名单内 sha 仍有 missing（漏刷 E 内文件）⇒ 判红（不得豁免）。"""
        paths = {"a": "M", self._BL21_PATH: "M"}      # E 还要求 "h"，但 "h" 缺失
        viol = closing_commit_violations_for_commit(self._BL21_SHA, paths, {"a", "h"})
        self.assertTrue(any("漏刷 E" in v for v in viol), viol)
        self.assertFalse(any("多出" in v for v in viol), viol)

    def test_bl21_counterexample_c_matching_sha_but_non_m_status_still_rejected(self):
        """AC3-c：名单内 sha 仍有 status!=M ⇒ 判红（不得豁免）。"""
        paths = {"a": "A", self._BL21_PATH: "M"}      # 交付包路径状态非 M
        viol = closing_commit_violations_for_commit(self._BL21_SHA, paths, {"a"})
        self.assertTrue(any("状态非 M" in v for v in viol), viol)
        self.assertFalse(any("多出" in v for v in viol), viol)

    def test_bl21_counterexample_d_matching_sha_but_other_extra_still_rejected(self):
        """AC3-d：名单内 sha 但 extra 含另一个未允许路径 ⇒ 判红（只豁免该路径）。"""
        paths = {"a": "M", self._BL21_PATH: "M", "README.md": "M"}
        viol = closing_commit_violations_for_commit(self._BL21_SHA, paths, {"a"})
        self.assertTrue(any("多出" in v for v in viol), viol)
        self.assertTrue(any("README.md" in v for v in viol), viol)
        # 被允许的那一个路径不应出现在“多出”报告里。
        self.assertFalse(any(self._BL21_PATH in v for v in viol), viol)

    def test_bl21_counterexample_e_empty_allowlist_same_as_baseline(self):
        """AC3-e / AC7：白名单为空时行为与现状完全一致（通用判据语义不变）。"""
        cases = [
            ({}, ["a", "b"]),
            ({"a": "M"}, ["a", "b"]),
            ({"a": "A"}, ["a"]),
            ({"a": "M", "b": "M"}, ["a"]),
        ]
        for paths, expected in cases:
            self.assertEqual(
                closing_commit_violations(paths, expected),
                closing_commit_violations_for_commit("0" * 40, paths, expected, allowlist={}),
            )
            self.assertEqual(
                closing_commit_violations(paths, expected),
                closing_commit_violations_for_commit(self._BL21_SHA, paths, expected, allowlist={}),
            )

    def test_bl21_evidence_closure_f5ede24_extra_is_exactly_the_allowlisted_path(self):
        """AC5：f5ede24 的 E 外 extra 恰为该单一路径；missing 空、状态全 M；应用 allowlist 后通过。

        证据锚点：git show --name-status --format= f5ede24^{commit}（非交付包改动恰为 1 个）。
        """
        sha = self._BL21_SHA
        # 真实提交必须存在（历史锚点）；若被重写，测试按 fail-closed 复红（见 BL-21）。
        parent = f"{sha}^"
        u_paths = delivery_paths_at(parent)
        self.assertTrue(u_paths)
        parent_bytes = {p: blob_bytes(parent, p) for p in u_paths}
        produced, fresh, errors = projection_output_at(sha, FIXED_CLOCK)
        self.assertEqual([], errors)
        self.assertTrue(produced)
        e_set = delivery_change_set(u_paths, parent_bytes, fresh)
        paths = commit_paths(sha)

        # 事实核对：extra 恰为该单一路径，missing 为空，状态全 M。
        got = set(paths)
        self.assertEqual(set(), set(e_set) - got, "f5ede24 不得有 E 内漏刷")
        self.assertEqual({self._BL21_PATH}, got - set(e_set),
                         "f5ede24 的 E 外 extra 必须恰为被允许的那一个治理面路径")
        self.assertTrue(all(s == "M" for s in paths.values()),
                        f"f5ede24 的 diff-tree 状态必须全为 M：{paths}")

        # 未应用 allowlist 时（通用判据）必须判红；应用 allowlist 后必须通过。
        raw = closing_commit_violations(paths, e_set)
        self.assertTrue(any("多出" in v for v in raw), raw)
        self.assertEqual([], closing_commit_violations_for_commit(sha, paths, e_set))


class CheckerSelfTest(unittest.TestCase):
    """反例自检：上面的判定函数**必须能红**（否则守卫是空的）。"""

    def test_order_checker_fires_on_wrong_order(self):
        pos = {"012": 0, "A": 1, "0": 2, "reproj": 3}
        self.assertEqual([], order_violations(pos, CONSTRAINTS))
        broken = dict(pos, **{"0": 0, "012": 2})     # change 0 早于 012
        self.assertTrue(order_violations(broken, CONSTRAINTS))
        broken2 = dict(pos, **{"reproj": 1})         # 重投影早于 change 0
        self.assertTrue(order_violations(broken2, CONSTRAINTS))

    def test_prefix_checker_fires_on_gap(self):
        pos = {"012": 0, "A": 1, "0": 2, "reproj": None}
        self.assertEqual([], prefix_violations(pos, GROUPS))
        gapped = {"012": 0, "A": None, "0": 2, "reproj": None}
        self.assertTrue(prefix_violations(gapped, GROUPS),
                        "change 0 已落地而 change A 未落地 ⇒ 必须判红")

    def test_path_set_checker_fires(self):
        self.assertEqual([], path_set_violations({"a": "M"}, must_contain=["a"]))
        self.assertTrue(path_set_violations({}, must_contain=["a"]))
        self.assertTrue(path_set_violations({"a": "M"}, must_not_contain=["a"]))
        self.assertTrue(path_set_violations({}, forbid_text="data_ownership",
                                            text="+  \"data_ownership\": []"))

    def test_steps_are_not_all_missing(self):
        """守卫本身不得整体空转：至少要能识别出已落地的步骤。"""
        steps = identify_steps()
        landed = [n for n, s in steps.items() if s]
        self.assertTrue(landed, "一个步骤都没识别出来 ⇒ 签名识别器坏了")



class Change0ContentTest(unittest.TestCase):
    """ADR-010 第 5 版 AC1(b) 的**解析级内容判据**（真夹具，change 0 落地后可判）。

    三态：change 0 未落地 ⇒ `skipTest`（**不可判定 ≠ 通过**）。判别力由
    `Change0CheckerSelfTest` 的合成反例证明，不靠本类的「当前恰好没违规」。
    """

    def test_fixture_diff_is_only_the_carrier_and_notes(self):
        steps = identify_steps()
        shas = steps.get("0_ALL") or []
        if not shas:
            self.skipTest("change 0 尚未落地 ⇒ 内容判据不可判定（不是通过）")
        base, head = f"{shas[0]}^", shas[-1]
        for path in MAIN_GRAPHS:
            viol = change0_content_violations(show_json(base, path), show_json(head, path))
            self.assertEqual([], viol, f"{path}：{viol}")

    def test_plan_fixture_diff_is_only_the_cascade(self):
        steps = identify_steps()
        shas = steps.get("0_ALL") or []
        if not shas:
            self.skipTest("change 0 尚未落地 ⇒ 级联判据不可判定（不是通过）")
        base, head = f"{shas[0]}^", shas[-1]
        for path in PLAN_FIXTURES:
            viol = plan_fixture_content_violations(show_json(base, path), show_json(head, path))
            self.assertEqual([], viol, f"{path}：{viol}")


class Change0CheckerSelfTest(unittest.TestCase):
    """反例自检：新加的两条内容判据**必须能红**（BL-5 的教训 = 条数不变 ≠ 判别力不变）。"""

    @staticmethod
    def _graph():
        """合成的基线图（**语义自洽**）：三个候选（O-001 被硬约束违反）、一个值层题（选项用自由 id）、
        两个主体（SH-001 可表达 / SH-002 不可表达）、一个硬约束 DRIVER。"""
        return {"nodes": [{"id": "O-001", "type": "OPTION", "data_ownership": ["中央"]},
                          {"id": "O-002", "type": "OPTION", "data_ownership": ["本地"]},
                          {"id": "O-003", "type": "OPTION", "data_ownership": ["本地"]},
                          {"id": "C-001", "type": "CHOICE", "status": "user_chosen",
                           "question": "值层题：希望哪种方式？",
                           "default_if_silent": "a", "decider": "SH-001", "beneficiary": "SH-001",
                           "proxy_note": "", "info_snapshot_hash": "sha256:snapshot",
                           "options": [{"option_id": "a"}, {"option_id": "b"}]},
                          {"id": "SH-001", "type": "SH", "can_express": True, "is_beneficiary": True},
                          {"id": "SH-002", "type": "SH", "can_express": False, "is_beneficiary": True},
                          {"id": "D-001", "type": "DRIVER", "kind": "constraint"}],
                "edges": [{"from": "D-001", "to": "O-001", "type": "assesses", "impact": "violated"},
                          {"from": "D-001", "to": "O-002", "type": "assesses", "impact": "satisfied"},
                          {"from": "D-001", "to": "O-003", "type": "assesses", "impact": "satisfied"},
                          {"from": "C-001", "to": "D-001", "type": "constrains"}],
                "meta": {"k": 1}}

    def _carrier(self):
        """合规的 change 0 结果图：新增一道全候选架构题 + 所有 assesses 边带上非空 note。

        ⚠️ 必须**全部字段合规**（I12⑤⑥⑦⑧⑨ 全部满足）：`recommendation` 取**未**被违反的候选
        （`O-003`；`O-001` 被 D-001 违反），`default_if_silent` 同为 `O-003`（⑥ 的等式），
        `decider == beneficiary`（⑦ 的 proxy_note 分支不触发），三个文本非空且无占位符（⑧）。
        否则「干净样本」本身就会被判红 ⇒ 判据的「能红」变成「一直红」，失去判别力。
        """
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE", "status": "user_chosen",
                             "question": "架构选型：选哪个候选方案？",
                             "default_if_silent": "O-003",
                             "decider": "SH-001", "beneficiary": "SH-001", "proxy_note": "",
                             "info_snapshot_hash": "sha256:snapshot",
                             "recommendation": {"option": "O-003", "reason": "依据 O-003 的成本与机制",
                                                "flip_condition": "若 O-002 的额度成本下降则改选 O-002"},
                             "options": [{"option_id": "O-001"}, {"option_id": "O-002"},
                                         {"option_id": "O-003"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "依据"
        return new

    def test_clean_carrier_diff_is_accepted(self):
        self.assertEqual([], change0_content_violations(self._graph(), self._carrier()))

    def test_reformats_alone_is_not_a_diff(self):
        """键序 / 缩进不算差异（`h(g)` 以 `sort_keys` 规范化 ⇒ 重格式化不改 `design_hash`）。

        ⚠️ 基准必须是**已合规**的终态图：未补载体 / 未补 note 时判红是**正确行为**
        （非空 `note` 是对终态的要求，不是对 diff 的要求），不能拿它当「格式误伤」的证据。
        """
        import json as _json
        good = self._carrier()
        reshuffled = _json.loads(_json.dumps(good, sort_keys=True))
        self.assertEqual([], change0_content_violations(self._graph(), reshuffled))

    def test_dropping_a_candidate_fires(self):
        """把被违反的候选滤掉 ⇒ 违反 D24 的全候选入题 ⇒ 必须红。"""
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE", "options": [{"option_id": "O-002"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "x"
        self.assertTrue(any("候选全集" in v for v in change0_content_violations(self._graph(), new)))

    def test_third_dimension_backfill_fires(self):
        """给既有 OPTION 补字段（012 那类改动混进 change 0）⇒ 必须红。"""
        new = self._graph()
        new["nodes"][0]["data_ownership"] = ["本地", "中央"]
        new["nodes"].append({"id": "C-002", "type": "CHOICE",
                             "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "x"
        self.assertTrue(any("既有节点内容被改动" in v for v in change0_content_violations(self._graph(), new)))

    def test_edge_swap_with_equal_count_fires(self):
        """「删一条补一条」保持条数不变 ⇒ 必须红（这正是只数条数的假绿面）。"""
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE",
                             "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        new["edges"] = [e for e in new["edges"] if not (e["type"] == "assesses" and e["to"] == "O-002")]
        new["edges"].append({"from": "D-009", "to": "O-001", "type": "assesses", "impact": "hit", "note": "x"})
        for e in new["edges"]:
            if e["type"] == "assesses" and "note" not in e:
                e["note"] = "x"
        self.assertTrue(change0_content_violations(self._graph(), new))

    def test_extra_key_on_assesses_fires(self):
        """给 assesses 边顺手加 `how`（schema 合法但越界）⇒ 必须红。"""
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE",
                             "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "x"
                e["how"] = "经缓存"
        self.assertTrue(any("除 note 外" in v for v in change0_content_violations(self._graph(), new)))

    def test_i12_vi_default_must_equal_recommendation(self):
        """I12⑥：两者**都合法**但不相等 ⇒ 必须红（判「∉ V_cur」抓不到这个漏洞）。"""
        new = self._carrier()
        node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
        node["default_if_silent"] = "O-002"   # O-002 同样合法 ⇒ 只有等式能抓到
        self.assertTrue(any("default_if_silent" in v for v in change0_content_violations(self._graph(), new)),
                        "default_if_silent != recommendation.option 未被判红")

    def test_i12_vii_subject_admission_fires(self):
        """I12⑦：主体不存在 / 不能表达 / 代决无依据 ⇒ 三种都必须红。"""
        for mutate, tag in (
            (lambda n: n.update({"decider": "SH-404"}), "不存在的 decider"),
            (lambda n: n.update({"decider": "SH-002"}), "can_express != true 的 decider"),
            (lambda n: n.update({"decider": "SH-001", "beneficiary": "SH-002", "proxy_note": ""}), "代决无 proxy_note"),
        ):
            new = self._carrier()
            node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
            mutate(node)
            self.assertTrue(change0_content_violations(self._graph(), new), f"{tag} 未被判红")

    def test_i12_vii_proxy_note_reference_fires(self):
        """I12⑦ 子句：proxy_note 与受益人无关 / 引用不存在的 id ⇒ 必须红（这是 D25 点名的原始反例之一）。"""
        new = self._carrier()
        node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
        node.update({"decider": "SH-001", "beneficiary": "SH-002", "proxy_note": "随便写点什么"})
        self.assertTrue(any("proxy_note" in v for v in change0_content_violations(self._graph(), new)),
                        "与受益人无关的 proxy_note 未被判红 ⇒ D25 承诺的反例仍未闭合")
        new2 = self._carrier()
        node2 = [n for n in new2["nodes"] if n["id"] == "C-002"][0]
        node2.update({"decider": "SH-001", "beneficiary": "SH-002", "proxy_note": "依据 V-999"})
        self.assertTrue(change0_content_violations(self._graph(), new2), "引用不存在的 id 未被判红")

    def test_i12_viii_shape_and_reference_fires(self):
        """I12⑧：空串 / 未解析占位符 / 引用不存在的 id ⇒ 三种都必须红。"""
        for mutate, tag in (
            (lambda n: n.update({"question": ""}), "空 question"),
            (lambda n: n["recommendation"].update({"reason": "见 {O-001}"}), "未解析占位符"),
            (lambda n: n["recommendation"].update({"reason": "依据 O-999"}), "引用不存在的 id"),
        ):
            new = self._carrier()
            node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
            mutate(node)
            self.assertTrue(change0_content_violations(self._graph(), new), f"{tag} 未被判红")

    def test_i12_ix_missing_snapshot_fires(self):
        """I12⑨：缺 info_snapshot_hash ⇒ 必须红（否则 I14 对它静默 skipped）。"""
        new = self._carrier()
        node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
        node.pop("info_snapshot_hash", None)
        self.assertTrue(any("info_snapshot_hash" in v for v in change0_content_violations(self._graph(), new)),
                        "缺 info_snapshot_hash 未被判红")

    def test_recommendation_or_chosen_on_violated_fires(self):
        """推荐 / 选中落在被硬约束违反的候选上 ⇒ I12⑤ 半边必须在 change 0 阶段就红。"""
        for field, value in (("option", "O-001"),):
            new = self._carrier()
            node = [n for n in new["nodes"] if n["id"] == "C-002"][0]
            node["recommendation"] = {"option": value}
            self.assertTrue(any("recommendation" in v for v in change0_content_violations(self._graph(), new)),
                            f"recommendation 命中被违反候选未被判红（field={field}）")
        new2 = self._carrier()
        node2 = [n for n in new2["nodes"] if n["id"] == "C-002"][0]
        node2["chosen"] = "O-001"
        self.assertTrue(any("chosen" in v for v in change0_content_violations(self._graph(), new2)),
                        "chosen 命中被违反候选未被判红")

    def test_window_only_counting_graph_commits_is_widened(self):
        """窗口内夹一个只碰 docs 的提交也必须进路径集判据（否则夹带无人看见）。"""
        steps = identify_steps()
        shas = steps.get("0_ALL") or []
        if not shas:
            self.skipTest("change 0 尚未落地 ⇒ 窗口形态不可判定")
        base = commit_list().index(shas[0])
        for sha in shas:
            self.assertGreaterEqual(commit_list().index(sha), base, "窗口出现早于首个改图提交的成员")

    def test_blank_note_fires(self):
        """补了 `note` 但是空白串 ⇒ 必须红（条件 4 要 `strip() ≠ ""`）。"""
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE",
                             "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "   "
        self.assertTrue(any("note 为空" in v for v in change0_content_violations(self._graph(), new)))

    def test_two_new_nodes_fire(self):
        new = self._graph()
        new["nodes"].append({"id": "C-002", "type": "CHOICE", "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        new["nodes"].append({"id": "O-004", "type": "OPTION"})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "x"
        self.assertTrue(any("新增节点数" in v for v in change0_content_violations(self._graph(), new)))

    def test_top_level_key_change_fires(self):
        new = self._graph()
        new["meta"] = {"k": 2}
        new["nodes"].append({"id": "C-002", "type": "CHOICE", "options": [{"option_id": "O-001"}, {"option_id": "O-002"}, {"option_id": "O-003"}]})
        for e in new["edges"]:
            if e["type"] == "assesses":
                e["note"] = "x"
        self.assertTrue(any("顶层键" in v for v in change0_content_violations(self._graph(), new)))

    def test_path_set_equal_checker_fires(self):
        """相等语义必须真的比子集语义严：混入额外路径 ⇒ 红；缺路径 ⇒ 红。"""
        ok = [{p: "M" for p in FROZEN_0}]
        self.assertEqual([], path_set_equal_violations(ok, FROZEN_0))
        self.assertTrue(path_set_equal_violations([{p: "M" for p in FROZEN_0} | {"docs/x.md": "M"}], FROZEN_0),
                        "混入冻结集之外的路径未被判红 ⇒ 相等语义退化成了子集语义")
        self.assertTrue(path_set_equal_violations([{"a": "M"}], FROZEN_0),
                        "路径缺失未被判红 ⇒ 级联未同批检不出来")
        # 两个提交各带一部分 ⇒ 并集相等可接受，但任一提交混入额外路径仍红
        half = FROZEN_0[:3]
        rest = FROZEN_0[3:]
        self.assertEqual([], path_set_equal_violations([{p: "M" for p in half}, {p: "M" for p in rest}], FROZEN_0))
        self.assertTrue(path_set_equal_violations([{p: "M" for p in half} | {"docs/y.md": "M"},
                                                   {p: "M" for p in rest}], FROZEN_0))

    def test_plan_content_checker_fires(self):
        base = {"design_hash": "sha256:old", "nodes": [], "edges": [],
                "critical_path": {"computed_from": "sha256:old", "derived": True}}
        good = {"design_hash": "sha256:new", "nodes": [], "edges": [],
                "critical_path": {"computed_from": "sha256:new", "derived": True}}
        self.assertEqual([], plan_fixture_content_violations(base, good))
        self.assertTrue(plan_fixture_content_violations(base, dict(base)), "未重算未被判红")
        stale = {"design_hash": "sha256:new", "nodes": [], "edges": [],
                 "critical_path": {"computed_from": "sha256:old", "derived": True}}
        self.assertTrue(plan_fixture_content_violations(base, stale), "computed_from 未跟着变 ⇒ 必须红")
        listy = {"design_hash": "sha256:new", "nodes": [], "edges": [],
                 "critical_path": {"computed_from": ["sha256:new"], "derived": True}}
        self.assertTrue(plan_fixture_content_violations(base, listy), "computed_from 写成列表未被判红")


if __name__ == "__main__":
    unittest.main()
