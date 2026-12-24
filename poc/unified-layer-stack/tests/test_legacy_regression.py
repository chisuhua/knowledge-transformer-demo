"""Task 13 · 非 live 回归总门禁 + 零改动面（AC-14）。

`run_legacy_regression()` 是单命令触发入口（`python3 tests/test_legacy_regression.py`
或由 verifier 调用）：依次执行三域 unittest + `sha256sum -c` + `git diff --exit-code`，
把每条命令的 rc 与摘要写入 `reports/legacy-regression.log`。

命令口径按 planner 修订后的 AC-14（feedback-20261224-001）：
- ① design tests **不设** `PROJECT_CLOCK`（既有 `ClockRestoreTest` 的 `restored` 与 env 冲突）；
- ③ compiler tests 用 `-t compiler/tests`（`compiler/tests` 无 `__init__.py`，`-t .` 不可导入）；
- ⑤ 零改动面按例外语义判定：唯一允许 `compiler/tests/test_single_impl.py` 的**纯增量**
  （新增行、无删除行），该命令可因此返回非零。
本模块如实记录每条命令 rc，不伪造全绿。
"""
import hashlib
import os
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
REPO = ROOT.parents[1]
REPORTS = ROOT / "reports"
BOUNDARY_PATHS = ("compiler", "workflow-transformer", "examples",
                  "docs/adr", "docs/architecture", "docs/research")
PURE_INCREMENT_EXCEPTION = "compiler/tests/test_single_impl.py"


def _git_diff() -> subprocess.CompletedProcess:
    return subprocess.run(["git", "diff", "--exit-code", "--", *BOUNDARY_PATHS],
                          cwd=str(REPO), capture_output=True, text=True, timeout=120)


def boundary_diff_is_pure_increment_exception(diff_text: str) -> bool:
    """除 `PURE_INCREMENT_EXCEPTION` 的纯增行外，边界目录不得有其它 diff。"""
    current = None
    changed_current = False
    for line in diff_text.splitlines():
        m = re.match(r"^diff --git a/(\S+) b/(\S+)", line)
        if m:
            if current is not None and changed_current:
                return False
            current = m.group(1)
            if current != PURE_INCREMENT_EXCEPTION:
                return False
            changed_current = False
            continue
        if current == PURE_INCREMENT_EXCEPTION and line.startswith("-") \
                and not line.startswith("---"):
            return False
        if current == PURE_INCREMENT_EXCEPTION and line.startswith("+") \
                and not line.startswith("+++"):
            changed_current = True
    return True


def _summary_line(proc: subprocess.CompletedProcess) -> str:
    """取**最后一行**非空摘要。

    `unittest` 的结果摘要（`Ran N tests` / `OK` / `FAILED (...)`）写 **stderr**，
    stdout 是用例输出 ⇒ **stderr 优先**；stderr 为空时回退 stdout 的最后一行
    （如 `sha256sum -c` 的 `OK` 行）。

    单行化（不保留换行）+ 截断 ⇒ 日志每条命令恒为一行，不会把 stderr 的多行
    堆栈拆成多行、也不会把非最后一行当摘要。
    """
    stderr_lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
    stdout_lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    lines = stderr_lines or stdout_lines
    return lines[-1][:200] if lines else ""


class LegacyRegressionTest(unittest.TestCase):
    def test_zero_diff_outside_poc(self):
        out = _git_diff()
        if out.returncode == 0:
            return
        self.assertTrue(
            boundary_diff_is_pure_increment_exception(out.stdout),
            "边界目录出现新增纯增量扫描行以外的 diff:\n" + out.stdout[:2000])


def run_legacy_regression(out_dir: str | pathlib.Path | None = None) -> dict:
    """单命令触发：跑三域 unittest + sha256sum + git diff，写 legacy-regression.log。"""
    out = pathlib.Path(out_dir) if out_dir else REPORTS
    out.mkdir(parents=True, exist_ok=True)
    # PATH 必须含 sys.executable 所在目录：子进程里被调用的 `python3` 要与当前 venv 同解释器
    # （否则落到系统 python 缺 jsonschema，compiler 测试假红）。
    # ⚠️ 不能 `.resolve()`：venv 的 python 是指向系统二进制的 symlink，解析后会丢 venv 的
    # site-packages 识别（仍是 ModuleNotFoundError: jsonschema）。
    env = {"PYTHONDONTWRITEBYTECODE": "1",
           "PATH": os.pathsep.join([
               str(pathlib.Path(sys.executable).parent),
               "/usr/local/bin", "/usr/bin", "/bin"]),
           "HOME": "/tmp"}
    commands = [
        ("design_tests",
         [sys.executable, "-m", "unittest", "discover", "-s",
          "workflow-transformer/design/tests"]),
        ("knowledge_tests",
         [sys.executable, "-m", "unittest", "discover", "-s",
          "workflow-transformer/knowledge/tests"]),
        ("compiler_tests",
         [sys.executable, "-m", "unittest", "discover", "-s", "compiler/tests",
          "-t", "compiler/tests"]),
        ("sha256sum", ["sha256sum", "-c", "compiler/fixtures/SHA256SUMS"]),
        ("boundary_diff",
         ["git", "diff", "--exit-code", "--", *BOUNDARY_PATHS]),
    ]
    lines = []
    records = []
    for name, argv in commands:
        proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True,
                              text=True, timeout=1800)
        summary = _summary_line(proc)
        records.append({"name": name, "rc": proc.returncode,
                        "argv": argv, "summary": summary})
        lines.append(f"[{name}] rc={proc.returncode} | {' '.join(argv)} | {summary}")
    boundary_ok = True
    boundary = next(r for r in records if r["name"] == "boundary_diff")
    if boundary["rc"] != 0:
        proc = subprocess.run(["git", "diff", "--", *BOUNDARY_PATHS], cwd=str(REPO),
                              capture_output=True, text=True, timeout=120)
        boundary_ok = boundary_diff_is_pure_increment_exception(proc.stdout)
    log_path = out / "legacy-regression.log"
    log_text = "\n".join(lines) + "\n"
    log_path.write_text(log_text, encoding="utf-8")
    return {
        "log_path": str(log_path),
        "log_sha256": "sha256:" + hashlib.sha256(log_text.encode("utf-8")).hexdigest(),
        "records": records,
        "boundary_diff_pure_increment_exception": boundary_ok,
        "all_ac_conditions_ok": (
            all(r["rc"] == 0 for r in records if r["name"] != "boundary_diff")
            and boundary_ok),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_legacy_regression(), ensure_ascii=False, indent=1))
