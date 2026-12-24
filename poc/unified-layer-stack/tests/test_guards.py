"""Task 9 · 9 条结构守卫 +「关掉它必须红」变异自检（AC-1、AC-11①）。

每条守卫都带一个变异样本（`tests/fixtures/mutants/`）：正例世界 scan 干净（rc=0），
把变异样本喂给同一检查器**必须**报出对应错误码（`mutant_rc!=0`）——防止空集恒真。
产物：`poc/unified-layer-stack/reports/guards.json`（含 `scan_hash` 与 9 项守卫记录）。
"""
import ast
import hashlib
import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
REPO = ROOT.parents[1]
IMPL_DIR = ROOT / "unified_layer_poc"
MUTANTS = ROOT / "tests" / "fixtures" / "mutants"
REPORTS = ROOT / "reports"
PREDICATES_DOC = REPO / "docs" / "architecture" / "unified-layer-poc-predicates.md"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.assess import UNCOMPUTED_FIELDS  # noqa: E402
from unified_layer_poc.adapters import base as adapter_base  # noqa: E402

GUARD_IDS = (
    "gate_no_envelope_input",
    "assess_pure_io_time",
    "poc_no_native_predicate_copy",
    "native_adapter_really_called",
    "uncomputed_not_default_zero",
    "no_gate_from_file_existence",
    "boundary_diff_zero",
    "deterministic_replay_hashseed",
    "live_not_in_default_verify",
)

BOUNDARY_PREFIXES = ("compiler/", "workflow-transformer/", "examples/",
                     "docs/adr/", "docs/architecture/", "docs/research/")
BOUNDARY_PURE_INCREMENT = "compiler/tests/test_single_impl.py"
FORBIDDEN_NETWORK_MODULES = frozenset({
    "socket", "urllib", "http", "requests", "ftplib", "smtplib", "telnetlib", "xmlrpc",
})
FORBIDDEN_ASSESS_MODULES = frozenset({
    "time", "datetime", "socket", "urllib", "http", "requests", "ftplib",
})
DOMAIN_MODULES = frozenset({
    "project", "validate", "check_artifacts", "ledger", "handoff",
    "check_handoff", "check_ledgers",
})
_NATIVE_PREDICATE_RE = re.compile(r"^(?:check_)?(?:kg\d+|i\d+|g[12])(?:_|$)")
_UL_PREDICATE_RE = re.compile(r"^ul\d+(?:_|$)")
_GATE_LIKE_RE = re.compile(r"(gate|allowed|lockable|authoriz|publishable)", re.IGNORECASE)


def _runtime_files():
    files = sorted(IMPL_DIR.rglob("*.py"))
    run_poc = ROOT / "run_poc.py"
    if run_poc.is_file():
        files.append(run_poc)
    return [p for p in files if "__pycache__" not in p.parts]


def _rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scan_hash() -> str:
    h = hashlib.sha256()
    for p in _runtime_files():
        h.update(_rel(p).encode("utf-8") + b"\0" + p.read_bytes())
    return "sha256:" + h.hexdigest()


# ---- AST 检查器 -------------------------------------------------------------


def detect_gate_no_envelope_input(text: str) -> list[dict]:
    hits = []
    for fn in ast.walk(ast.parse(text)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = list(fn.args.args) + list(fn.args.kwonlyargs) + list(fn.args.posonlyargs)
        for arg in args:
            ann = ast.unparse(arg.annotation) if arg.annotation is not None else ""
            if "envelope" in arg.arg.lower() or "UnifiedRunEnvelope" in ann:
                hits.append({"code": "gate_envelope_input", "where": fn.name, "line": fn.lineno})
    return hits


def detect_assess_pure_io_time(text: str) -> list[dict]:
    hits = []
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in FORBIDDEN_ASSESS_MODULES:
                    hits.append({"code": "assess_impure_import", "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in FORBIDDEN_ASSESS_MODULES:
                hits.append({"code": "assess_impure_import", "line": node.lineno})
        elif isinstance(node, ast.Attribute) and node.attr == "environ" \
                and isinstance(node.value, ast.Name) and node.value.id == "os":
            hits.append({"code": "assess_reads_environ", "line": node.lineno})
        elif isinstance(node, ast.Name) and node.id == "Store":
            hits.append({"code": "assess_uses_store", "line": node.lineno})
    return hits


def detect_native_predicate_copy(text: str, rel_path: str) -> list[dict]:
    hits = []
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in DOMAIN_MODULES or "workflow-transformer" in a.name:
                    hits.append({"code": "native_domain_import", "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod.split(".")[0] in DOMAIN_MODULES or "workflow-transformer" in mod:
                hits.append({"code": "native_domain_import", "line": node.lineno})
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if _NATIVE_PREDICATE_RE.match(node.name):
                hits.append({"code": "native_predicate_copy", "where": node.name})
            elif _UL_PREDICATE_RE.match(node.name) and not rel_path.endswith("ul.py"):
                hits.append({"code": "ul_predicate_copy", "where": node.name})
    return hits


def detect_uncomputed_not_default_zero(text: str) -> list[dict]:
    hits = []
    fields = set(UNCOMPUTED_FIELDS)
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get" and len(node.args) >= 2):
            continue
        key = node.args[0]
        if not (isinstance(key, ast.Constant) and key.value in fields):
            continue
        default = node.args[1]
        if isinstance(default, ast.Constant) and default.value in (0, False, None, ""):
            hits.append({"code": "uncomputed_default_zero", "line": node.lineno})
        elif isinstance(default, (ast.List, ast.Dict)) and not default.elts and not default.keys:
            hits.append({"code": "uncomputed_default_zero", "line": node.lineno})
    return hits


def detect_gate_from_file_existence(text: str) -> list[dict]:
    hits = []
    for fn in ast.walk(ast.parse(text)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not _GATE_LIKE_RE.search(fn.name):
            continue
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr in ("exists", "is_file", "is_dir"):
                hits.append({"code": "gate_file_existence", "where": fn.name})
                break
    return hits


def detect_network_imports(text: str) -> list[dict]:
    hits = []
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in FORBIDDEN_NETWORK_MODULES:
                    hits.append({"code": "live_network_import", "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in FORBIDDEN_NETWORK_MODULES:
                hits.append({"code": "live_network_import", "line": node.lineno})
    return hits


def detect_boundary_diff(diff_text: str) -> list[dict]:
    hits = []
    current = None
    for line in diff_text.splitlines():
        m = re.match(r"^diff --git a/(\S+) b/(\S+)", line)
        if m:
            current = m.group(1)
            continue
        if current is None or line.startswith("---") or line.startswith("+++"):
            continue
        if line.startswith("-"):
            if current == BOUNDARY_PURE_INCREMENT:
                hits.append({"code": "boundary_existing_assertion_changed", "path": current})
            elif current.startswith(BOUNDARY_PREFIXES):
                hits.append({"code": "boundary_diff_nonzero", "path": current})
    return hits


# ---- 运行时探针 -------------------------------------------------------------


def _run_probe(argv: list[str], env_variant: int) -> bytes:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": tempfile.gettempdir(),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONPATH": "",
    }
    if env_variant == 0:
        env.update({"PYTHONHASHSEED": "1", "TZ": "UTC", "LANG": "C", "LC_ALL": "C"})
    else:
        env.update({"PYTHONHASHSEED": "7", "TZ": "Asia/Tokyo",
                    "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"})
    with tempfile.TemporaryDirectory(prefix="ulp-guard-cwd-") as cwd:
        proc = subprocess.run([sys.executable, *argv], cwd=cwd, env=env,
                              capture_output=True, timeout=60)
        if proc.returncode != 0:
            return b"PROBE_FAILED:" + proc.stderr
        return proc.stdout


def _determinism_probe(argv: list[str]) -> list[dict]:
    a = _run_probe(argv, 0)
    b = _run_probe(argv, 1)
    return [] if a == b else [{"code": "deterministic_output_mismatch"}]


def _positive_determinism_script() -> str:
    return (
        "import sys; sys.path.insert(0, %r)\n"
        "from unified_layer_poc.canonical import canonical_json\n"
        "from unified_layer_poc.orchestrator import pollution_verdict\n"
        "from unified_layer_poc.bridge import build_bundle, build_bundle_view, build_report\n"
        "v = pollution_verdict(generated={'b','a','c'}, written=set(), read=set(), injected=set())\n"
        "b = build_bundle(claims=[{'claim_id':'c1','namespace':'kb'}], world_entries=[], "
        "rule_bindings=[], view_version=1, registry_version=1)\n"
        "w = build_bundle_view(b, allowed_namespaces=['kb'], role='evaluator', phase='pre_gate')\n"
        "r = build_report(b, graph_hash='sha256:g', assessment_input_hashes=['sha256:h'])\n"
        "sys.stdout.write(canonical_json({'v': v, 'bundle_hash': b['bundle_hash'], "
        "'view_hash': w['view_hash'], 'report_hash': r['report_hash']}).decode())\n"
        % str(ROOT)
    )


def _assess_probe_script() -> str:
    return (
        "import sys; sys.path.insert(0, %r)\n"
        "from unified_layer_poc.assess import assess, snapshot_content_hash\n"
        "from unified_layer_poc.canonical import canonical_json\n"
        "snap = {'compiled_target_ids': ['c1'], "
        "'arguments_graph': {'nodes': {'c1': {'id':'c1','type':'claim','premises':[]}}, "
        "'support_edges': []}, 'claims_projection': {'c1': {'content_type':'verbatim',"
        "'provenance':'observed','effective_status':'verified','source_hash':'sha256:'+'a'*64,"
        "'anchor':'p1','quote':'q'}}, 'world_registry_projection': {}, 'rules_projection': {}, "
        "'unresolved_world_conflicts': [], 'evaluator_version': 'poc-assess/0.1', "
        "'scope': {'namespace':'kb'}, 'visible_namespaces': ['kb']}\n"
        "snap['frozen_snapshot_hash'] = snapshot_content_hash(snap)\n"
        "ctx = {'view_version':1,'registry_version':1,'evaluation_time':'2026-01-01T00:00:00Z',"
        "'timezone':'UTC','visible_context_hash':'sha256:'+'b'*64,'certificate_policy':{"
        "'allow_external':False,'allow_world_only':False,'min_document_leaf_count':1,"
        "'require_all_document_leaves_verified':True},'proposition_policy_ref':'prop:c1'}\n"
        "out = assess('c1', snap, ctx)\n"
        "sys.stdout.write(canonical_json(out).decode())\n" % str(ROOT)
    )


def _load_mutant_runner():
    path = MUTANTS / "adapter_ignores_exit.py"
    spec = importlib.util.spec_from_file_location("_mutant_adapter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run


def _adapter_exit_probe(runner) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="ulp-guard-adapter-") as d:
        script = pathlib.Path(d) / "validate.py"
        script.write_text("import sys\nsys.exit(7)\n", encoding="utf-8")
        result = runner([sys.executable, str(script)])
        code = result.get("failure_code") if isinstance(result, dict) else getattr(
            result, "failure_code", None)
        if code != "nonzero_exit":
            return [{"code": "adapter_exit_code_not_consumed", "got": code}]
        return []


def _real_boundary_diff() -> str:
    proc = subprocess.run(
        ["git", "diff", "--", "compiler", "workflow-transformer", "examples",
         "docs/adr", "docs/architecture", "docs/research"],
        cwd=str(REPO), capture_output=True, text=True, timeout=60)
    return proc.stdout


# ---- 守卫装配 ---------------------------------------------------------------


def _guard(guard_id: str, positive_findings: list, mutant_findings: list,
           mutant_path: pathlib.Path) -> dict:
    return {
        "id": guard_id,
        "guard_id": guard_id,
        "positive_rc": 0 if not positive_findings else 1,
        "mutant_rc": 1 if mutant_findings else 0,
        "mutant_detected": bool(mutant_findings),
        "mutant_error_code": mutant_findings[0]["code"] if mutant_findings else "",
        "mutant_hash": "sha256:" + _sha256(mutant_path.read_bytes()),
        "positive_findings": positive_findings,
    }


def build_guards() -> list[dict]:
    texts = {_rel(p): p.read_text(encoding="utf-8") for p in _runtime_files()}
    guards: list[dict] = []

    gate_text = texts.get("unified_layer_poc/gate.py", "")
    mutant = MUTANTS / "gate_envelope_param.py"
    guards.append(_guard(
        "gate_no_envelope_input",
        detect_gate_no_envelope_input(gate_text),
        detect_gate_no_envelope_input(mutant.read_text(encoding="utf-8")), mutant))

    assess_text = texts.get("unified_layer_poc/assess.py", "")
    mutant = MUTANTS / "assess_impure.py"
    positive_assess = detect_assess_pure_io_time(assess_text)
    positive_assess += _determinism_probe(["-c", _assess_probe_script()])
    guards.append(_guard(
        "assess_pure_io_time", positive_assess,
        detect_assess_pure_io_time(mutant.read_text(encoding="utf-8")), mutant))

    positive_copy, mutant_copy = [], []
    for rel_path, text in texts.items():
        positive_copy.extend(detect_native_predicate_copy(text, rel_path))
    mutant = MUTANTS / "native_predicate_copy.py"
    mutant_copy = detect_native_predicate_copy(mutant.read_text(encoding="utf-8"),
                                               _rel(mutant))
    guards.append(_guard("poc_no_native_predicate_copy",
                         positive_copy, mutant_copy, mutant))

    mutant = MUTANTS / "adapter_ignores_exit.py"
    positive_adapter = _adapter_exit_probe(adapter_base.run)
    mutant_adapter = _adapter_exit_probe(_load_mutant_runner())
    guards.append(_guard("native_adapter_really_called",
                         positive_adapter, mutant_adapter, mutant))

    positive_uncomputed, mutant_uncomputed = [], []
    for text in texts.values():
        positive_uncomputed.extend(detect_uncomputed_not_default_zero(text))
    mutant = MUTANTS / "uncomputed_default_zero.py"
    mutant_uncomputed = detect_uncomputed_not_default_zero(
        mutant.read_text(encoding="utf-8"))
    guards.append(_guard("uncomputed_not_default_zero",
                         positive_uncomputed, mutant_uncomputed, mutant))

    positive_existence = []
    for text in texts.values():
        positive_existence.extend(detect_gate_from_file_existence(text))
    mutant = MUTANTS / "gate_from_file_existence.py"
    mutant_existence = detect_gate_from_file_existence(
        mutant.read_text(encoding="utf-8"))
    guards.append(_guard("no_gate_from_file_existence",
                         positive_existence, mutant_existence, mutant))

    mutant = MUTANTS / "boundary_diff_violation.txt"
    positive_boundary = detect_boundary_diff(_real_boundary_diff())
    mutant_boundary = detect_boundary_diff(mutant.read_text(encoding="utf-8"))
    guards.append(_guard("boundary_diff_zero",
                         positive_boundary, mutant_boundary, mutant))

    mutant = MUTANTS / "nondeterministic_hashseed.py"
    positive_determinism = _determinism_probe(["-c", _positive_determinism_script()])
    mutant_determinism = _determinism_probe([str(mutant)])
    guards.append(_guard("deterministic_replay_hashseed",
                         positive_determinism, mutant_determinism, mutant))

    positive_live = []
    for text in texts.values():
        positive_live.extend(detect_network_imports(text))
    mutant = MUTANTS / "live_network_import.py"
    mutant_live = detect_network_imports(mutant.read_text(encoding="utf-8"))
    guards.append(_guard("live_not_in_default_verify",
                         positive_live, mutant_live, mutant))

    assert [g["guard_id"] for g in guards] == list(GUARD_IDS)
    return guards


ALL_GUARDS = build_guards()


def ul_ids_in_doc() -> set[str]:
    return set(re.findall(r"\|\s*`(UL\d+)`\s*\|",
                          PREDICATES_DOC.read_text(encoding="utf-8")))


def ul_ids_in_impl() -> set[str]:
    return set(re.findall(r"\b(UL\d+)\b",
                          (IMPL_DIR / "ul.py").read_text(encoding="utf-8")))


def ul_ids_in_tests() -> set[str]:
    ids: set[str] = set()
    for p in (ROOT / "tests").glob("test_*.py"):
        ids |= set(re.findall(r"\b(UL\d+)\b", p.read_text(encoding="utf-8")))
    return ids


class GuardSelfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / "guards.json").write_text(
            __import__("json").dumps(
                {"scan_hash": scan_hash(), "guards": ALL_GUARDS},
                ensure_ascii=False, indent=1, sort_keys=True) + "\n",
            encoding="utf-8")

    def test_each_guard_has_mutant(self):
        self.assertEqual(len(ALL_GUARDS), 9)
        self.assertEqual([g["guard_id"] for g in ALL_GUARDS], list(GUARD_IDS))
        for guard in ALL_GUARDS:
            with self.subTest(guard=guard["guard_id"]):
                self.assertTrue(guard["mutant_detected"])
                self.assertTrue(guard["mutant_error_code"])
                self.assertNotEqual(guard["mutant_rc"], 0)
                self.assertEqual(guard["positive_rc"], 0)

    def test_mutant_hashes_are_pinned(self):
        for guard in ALL_GUARDS:
            self.assertRegex(guard["mutant_hash"], r"^sha256:[0-9a-f]{64}$")

    def test_guards_report_artifact_matches_recomputation(self):
        data = __import__("json").loads((REPORTS / "guards.json").read_text(encoding="utf-8"))
        self.assertEqual(data["scan_hash"], scan_hash())
        self.assertEqual(len(data["guards"]), 9)
        for item in data["guards"]:
            for key in ("guard_id", "positive_rc", "mutant_rc",
                        "mutant_error_code", "mutant_hash"):
                self.assertIn(key, item)

    def test_ul_id_sets_equal_in_doc_impl_test(self):
        doc = ul_ids_in_doc()
        self.assertEqual(doc, {"UL1", "UL2", "UL3", "UL4", "UL5", "UL6"})
        self.assertEqual(doc, ul_ids_in_impl())
        self.assertEqual(doc, ul_ids_in_tests())


if __name__ == "__main__":
    unittest.main()
