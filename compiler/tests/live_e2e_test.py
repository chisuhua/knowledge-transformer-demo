"""真 E2E 测试（live）。

两个显式运行的 live 测试（文件名不以 `test_` 开头 ⇒ 不进入默认 `unittest discover`）：

1. `HostSessionRequirementToArtifactE2ETest`
   **第一个真 E2E**：原始需求 → 真实 **host-session** 模型调用 → JSON patch（ops）
   → 原子应用与 `patch_applied` 台账 → 域校验器 `validate.py` → `project.py` 投影
   → `check_artifacts.py` 一致性校验 → 断言最终 artifact 内容来自模型 patch。
   - 只把 requirement 放进空运行目录（`raw/requirement.txt`），不读任何夹具/答案图；
   - 每次模型调用 = 一个 fresh host session（ADR-002 §4.1），真实 provider/model 取自
     宿主 assistant 消息的 `model` 字段（非 fake / unknown）；
   - 不注入 fake / monkeypatch；校验失败 ⇒ 带错误反馈换新 session 重试（至多 3 次）。
   - ⚠️ 本测试**直接调用 host-session 适配层**，不经过 `runner.run()` 的准入探测：
     P-2「角色调用同 spawn 路径」仍是 architect 开放项（`role_calls_isolated=False` ⇒
     `undecidable`）。这里验证的是 requirement→patch→artifact 链路本身，不声称默认后端
     已通过 P-2 准入。

2. `LiveLlmApiE2ETest`
   `llm-api` 后端的真实 HTTP 端到端 run（需 `E2E_LLM_*` 环境变量；缺环境变量 ⇒
   fail，不得 skip 算绿，见 improvement `design-e2e-flow` A1）。

显式运行（host-session 链）：

    python3 compiler/tests/live_e2e_test.py -v -k HostSession

`llm-api` 真实调用：

    E2E_LLM_ENDPOINT=https://.../v1/chat/completions \\
    E2E_LLM_API_KEY=... E2E_LLM_PROVIDER=... E2E_LLM_MODEL=... \\
    python3 compiler/tests/live_e2e_test.py -v -k LlmApi
"""
import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.backends.host_session.adapter import HostSessionBackend  # noqa: E402
from kernel.ledger import Ledger  # noqa: E402
from kernel.runner import RunOptions, run  # noqa: E402

DESIGN_DIR = ROOT / "workflow-transformer" / "design"
RUNS_ROOT = ROOT / "compiler" / "runs"
REQUIREMENT = "我需要一个离线个人笔记工具：打开就能记，不联网，单文件部署，手机也能只读查看。"
MAX_ATTEMPTS = 3


def canon_hash(graph: dict) -> str:
    """与 `workflow-transformer/design/project.py::h` 同口径的图哈希。"""
    raw = json.dumps(graph, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def extract_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2:
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError("模型输出里没有 JSON 对象")


def parse_ops(text: str) -> list:
    obj = extract_json(text)
    ops = obj.get("ops") if isinstance(obj, dict) else None
    if not isinstance(ops, list) or not ops:
        raise ValueError("patch 缺少非空 ops 数组")
    for idx, op in enumerate(ops):
        if not isinstance(op, dict) or op.get("op") not in ("add_node", "add_edge"):
            raise ValueError("op[%d] 非法：%r" % (idx, op))
        extra = set(op) - {"op", "node", "edge"}
        if extra:
            raise ValueError("op[%d] 含额外键：%s" % (idx, sorted(extra)))
        if op["op"] == "add_node":
            node = op.get("node")
            if not isinstance(node, dict) or not node.get("id") or not node.get("type"):
                raise ValueError("op[%d] add_node 缺 node/id/type" % idx)
        else:
            edge = op.get("edge")
            if not isinstance(edge, dict) or not all(
                    edge.get(k) for k in ("from", "to", "type")):
                raise ValueError("op[%d] add_edge 缺 from/to/type" % idx)
    return ops


def apply_ops(graph: dict, ops: list) -> dict:
    """原子应用 patch：副本上应用，任一项失败即抛错（不污染原图）。"""
    g = copy.deepcopy(graph)
    node_ids = {n.get("id") for n in g.get("nodes", [])}
    for idx, op in enumerate(ops):
        if op["op"] == "add_node":
            node = copy.deepcopy(op["node"])
            if node["id"] in node_ids:
                raise ValueError("op[%d] 重复节点 id：%s" % (idx, node["id"]))
            g["nodes"].append(node)
            node_ids.add(node["id"])
        else:
            edge = copy.deepcopy(op["edge"])
            missing = [x for x in (edge["from"], edge["to"]) if x not in node_ids]
            if missing:
                raise ValueError("op[%d] 边端点不存在：%s" % (idx, missing))
            g["edges"].append(edge)
    return g


def _domain_env() -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PROJECT_CLOCK"] = "1970-01-01T00:00:00Z"
    return env


def structure_fails(graph: dict, run_dir: pathlib.Path) -> list:
    """用域实现 `validate.validate_structure` 做 schema + 引用 + 原话保真校验。"""
    fd, tmp = tempfile.mkstemp(prefix=".candidate-", suffix=".json", dir=str(run_dir))
    os.close(fd)
    path = pathlib.Path(tmp)
    try:
        path.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
        code = (
            "import sys\n"
            "sys.dont_write_bytecode = True\n"
            f"sys.path.insert(0, {str(DESIGN_DIR)!r})\n"
            "import validate\n"
            f"rep = validate.validate_structure({str(path)!r})\n"
            "out = [f'{i[1]}: {i[2]}' for i in rep.items if i[0] == 'FAIL']\n"
            "print('\\n'.join(out))\n"
            "sys.exit(1 if out else 0)\n"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True,
                              text=True, env=_domain_env(), cwd=str(ROOT))
        if proc.returncode == 0:
            return []
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        if not lines:
            lines = [ln.strip() for ln in proc.stderr.splitlines() if ln.strip()]
        return lines or ["validate_structure failed rc=%s" % proc.returncode]
    finally:
        path.unlink(missing_ok=True)


def _run_design_script(script: str, graph_path: pathlib.Path):
    return subprocess.run(
        [sys.executable, str(DESIGN_DIR / script), str(graph_path)],
        capture_output=True, text=True, env=_domain_env(), cwd=str(ROOT),
    )


def _node(graph: dict, node_id: str) -> dict:
    for node in graph.get("nodes", []):
        if node.get("id") == node_id:
            return node
    raise AssertionError("图内缺少节点 %s" % node_id)


def _phase1_prompt(requirement: str) -> str:
    return f"""你是设计编译器的 specifier 角色。仅根据原始需求生成 JSON patch ops（add_node/add_edge），不要调用工具，不要输出解释或代码围栏，只输出一个 JSON 对象 {{"ops":[...]}}。ops 每项只允许键 op 与 node（或 op 与 edge），禁止任何额外键；op 的取值只能是 add_node 或 add_edge，禁止 add 简写；必须完整输出全部节点与边，不要省略。

原始需求：{requirement}
内核已建 SH-001（唯一使用者）与 V-001（需求原文片段，attributed_to=SH-001），不要重复创建。

只创建以下 2 个节点与 2 条边（字段必须完整且非空，文本简明）：
1) {{"op":"add_node","node":{{"id":"N-001","type":"NEED","statement":"...","inference_basis":"...","confidence":"high","falsifier":"...","origin":"stated","subject":"SH-001"}}}}
2) {{"op":"add_node","node":{{"id":"R-001","type":"REQ","statement":"...","kind":"functional","acceptance":["..."],"strength":"hard"}}}}
3) {{"op":"add_edge","edge":{{"from":"V-001","to":"N-001","type":"expresses"}}}}
4) {{"op":"add_edge","edge":{{"from":"N-001","to":"R-001","type":"refines"}}}}
只输出 JSON。"""


def _phase2_prompt(requirement: str, graph: dict) -> str:
    need = _node(graph, "N-001")
    req = _node(graph, "R-001")
    return f"""你是设计编译器的 driver / architect / evaluator 角色。仅根据原始需求与已有节点信息生成 JSON patch ops，不要调用工具，不要输出解释或代码围栏，只输出一个 JSON 对象 {{"ops":[...]}}。ops 每项只允许键 op 与 node（或 op 与 edge），禁止任何额外键；op 的取值只能是 add_node 或 add_edge，禁止 add 简写；必须完整输出全部节点与边，不要省略。

原始需求：{requirement}
已有节点：N-001 NEED = {need['statement']}；R-001 REQ = {req['statement']}；SH-001 唯一使用者。

必须且只创建下列节点与边：
1) DRIVER D-001: {{"id":"D-001","type":"DRIVER","kind":"constraint","metric":"...","target":"...","weight":0.9,"source_ref":"R-001","measurement":{{"method":"...","verifiable":true}}}}
2) OPTION O-001: {{"id":"O-001","type":"OPTION","instance":"A","style":"...","decomposition":["..."],"mechanisms":["..."],"costs":["..."],"data_ownership":["..."]}}（data_ownership 必须是字符串数组，不能是字符串）
3) OPTION O-002: {{"id":"O-002","type":"OPTION","instance":"B","style":"...","decomposition":["..."],"mechanisms":["..."],"costs":["..."],"data_ownership":["..."]}}（data_ownership 必须是字符串数组，不能是字符串）
4) CHOICE C-001: {{"id":"C-001","type":"CHOICE","question":"...","options":[{{"option_id":"O-001","label":"...","consequence":"...","difference":"..."}},{{"option_id":"O-002","label":"...","consequence":"...","difference":"..."}}],"deadline_stage":"GATE2","default_if_silent":"O-001","status":"user_chosen","chosen":"O-001","decider":"SH-001","beneficiary":"SH-001","recommendation":{{"option":"O-001","reason":"...","flip_condition":"..."}}}}
5) 边 {{"op":"add_edge","edge":{{"from":"R-001","to":"D-001","type":"derives"}}}}
6) 边 {{"op":"add_edge","edge":{{"from":"O-001","to":"N-001","type":"serves","how":"至少四字"}}}}
7) 边 {{"op":"add_edge","edge":{{"from":"O-002","to":"N-001","type":"serves","how":"至少四字"}}}}
8) 边 {{"op":"add_edge","edge":{{"from":"O-001","to":"D-001","type":"claims","impact":"satisfied"}}}}
9) 边 {{"op":"add_edge","edge":{{"from":"O-002","to":"D-001","type":"claims","impact":"neutral"}}}}
10) 边 {{"op":"add_edge","edge":{{"from":"D-001","to":"O-001","type":"assesses","impact":"satisfied"}}}}
11) 边 {{"op":"add_edge","edge":{{"from":"D-001","to":"O-002","type":"assesses","impact":"neutral"}}}}
边的字段只允许 from/to/type/impact/how。只输出 JSON。"""


def _phase3_prompt(requirement: str, graph: dict) -> str:
    o1 = _node(graph, "O-001")
    o2 = _node(graph, "O-002")
    c1 = _node(graph, "C-001")
    reason = (c1.get("recommendation") or {}).get("reason", "")
    return f"""你是设计编译器的 author 角色。仅根据原始需求与已选方案生成 JSON patch ops，不要调用工具，不要输出解释或代码围栏，只输出一个 JSON 对象 {{"ops":[...]}}。ops 每项只允许键 op 与 node（或 op 与 edge），禁止任何额外键；op 的取值只能是 add_node 或 add_edge，禁止 add 简写；必须完整输出全部节点与边，不要省略。

原始需求：{requirement}
已选架构方案：O-001（{o1.get('style', '')}）；被否方案：O-002（{o2.get('style', '')}）；推荐理由：{reason}

必须且只创建下列节点与边：
1) ADR A-001: {{"id":"A-001","type":"ADR","status":"accepted","context":"...","decision":"...","consequences":{{"positive":["..."],"negative":["..."],"tensions_resolved":[]}},"approved_by":"human"}}（negative 恰好 1 项）
2) DESIGN DSN-001: {{"id":"DSN-001","type":"DESIGN","adr_ref":"A-001","approach":"...","decomposition":[{{"element_id":"E-001","name":"...","kind":"component","responsibility":"...","rationale":"至少八个字符的设计理由"}}],"design_invariants":["..."],"mitigations":[{{"consequence":"...","how":"至少六个字符的缓解方式"}}]}}（mitigations 恰好 1 项）
3) ELEM E-001: {{"id":"E-001","type":"ELEM","name":"...","kind":"component","responsibility":"...","source_reqs":["R-001"]}}
4) SCENARIO S-001: {{"id":"S-001","type":"SCENARIO","trigger":"...","steps":[{{"from":"SH-001","to":"E-001","action":"..."}}]}}
5) MS M-001: {{"id":"M-001","type":"MS","deliverable":"...","depends_on":[],"verifies_reqs":["R-001"],"exit_criteria":"..."}}
6) 边 {{"op":"add_edge","edge":{{"from":"O-001","to":"A-001","type":"selected_as"}}}}
7) 边 {{"op":"add_edge","edge":{{"from":"O-002","to":"A-001","type":"rejected_in","note":"..."}}}}
8) 边 {{"op":"add_edge","edge":{{"from":"A-001","to":"DSN-001","type":"specifies"}}}}
9) 边 {{"op":"add_edge","edge":{{"from":"DSN-001","to":"E-001","type":"justifies"}}}}
10) 边 {{"op":"add_edge","edge":{{"from":"E-001","to":"R-001","type":"realizes"}}}}
11) 边 {{"op":"add_edge","edge":{{"from":"M-001","to":"R-001","type":"verifies"}}}}
边的字段只允许 from/to/type/note。只输出 JSON。"""


class HostSessionRequirementToArtifactE2ETest(unittest.TestCase):
    """第一个真 E2E：requirement → 真实 host-session patch → artifact → 校验。"""

    def _host_call(self, prompt: str):
        """一次真实 host-session 模型调用（fresh session；结束时删除会话）。"""
        backend = HostSessionBackend()
        session = None
        try:
            session = backend.start_session()
            session.feed([prompt])
            raw = session.collect_patch()
            provider, model = session.observe_provider_model()
            return session.session_id, raw, provider, model
        finally:
            if session is not None:
                subprocess.run(
                    ["opencode", "api", "delete", "/api/session/" + session.session_id],
                    capture_output=True, text=True, timeout=30,
                )

    def _generate_phase(self, role, prompt_fn, graph, run_dir, raw_dir, ledger):
        errors = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            prompt = prompt_fn(graph)
            if errors:
                prompt += (
                    "\n\n上次输出未通过校验，错误如下：\n- " + "\n- ".join(errors[-8:]) +
                    "\n请修正上述问题后重新完整输出 JSON。"
                )
            sid, raw, provider, model = self._host_call(prompt)
            raw_name = "%s-%d.txt" % (role, attempt)
            (raw_dir / raw_name).write_text(raw, encoding="utf-8")
            ledger.append("model_called", backend="host-session", payload={
                "session_id": sid, "provider": provider, "model": model,
                "role": role,
                "prompt_hash": sha256_text(prompt),
                "raw_output_hash": sha256_text(raw),
                "finish_reason": "stop",
                "raw_ref": "raw/" + raw_name,
            })
            try:
                ops = parse_ops(raw)
                candidate = apply_ops(graph, ops)
                fails = structure_fails(candidate, run_dir)
                if fails:
                    raise ValueError("结构校验 FAIL：" + " | ".join(fails[:8]))
                if role == "author":
                    graph_path = run_dir / "graph.json"
                    graph_path.write_text(
                        json.dumps(candidate, ensure_ascii=False, indent=1),
                        encoding="utf-8")
                    proc = _run_design_script("validate.py", graph_path)
                    if proc.returncode != 0:
                        fails = [ln.strip() for ln in proc.stdout.splitlines()
                                 if "[FAIL]" in ln][:10]
                        raise ValueError("域校验 FAIL：" + " | ".join(
                            fails or [proc.stderr.strip()[:400]]))
                before, after = canon_hash(graph), canon_hash(candidate)
                ledger.record_patch_applied(before, after, ops)
                return candidate
            except Exception as exc:
                errors.append("%s（第 %d 次）：%s" % (role, attempt, exc))
                if attempt == MAX_ATTEMPTS:
                    self.fail("%s 阶段 %d 次尝试后仍失败：%s" % (
                        role, MAX_ATTEMPTS, " | ".join(errors)))
        raise AssertionError("unreachable")

    def test_requirement_to_patch_to_artifacts_via_real_host_session(self):
        run_id = os.environ.get("E2E_HOST_RUN_ID") or (
            "e2e-host-%s-%d" % (time.strftime("%Y%m%dT%H%M%S"), os.getpid()))
        run_dir = RUNS_ROOT / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        raw_dir = run_dir / "raw"
        raw_dir.mkdir()
        (raw_dir / "requirement.txt").write_text(REQUIREMENT, encoding="utf-8")
        ledger_path = run_dir / "events.jsonl"
        ledger = Ledger(ledger_path, run_id=run_id)
        ledger.append("run_started", backend="host-session",
                      backend_source="explicit", payload={})

        graph = {"version": "1.0", "project": "design-e2e-live",
                 "raw_requirement": REQUIREMENT, "goal": REQUIREMENT,
                 "nodes": [], "edges": []}
        # 内核前置：raw_requirement → VOICE / SH（ADR-001：不是模型语义职责）
        bootstrap_ops = [
            {"op": "add_node", "node": {
                "id": "SH-001", "type": "SH", "role": "单一使用者",
                "can_express": True, "is_beneficiary": True}},
            {"op": "add_node", "node": {
                "id": "V-001", "type": "VOICE", "text": REQUIREMENT,
                "span": [0, len(REQUIREMENT)], "source": "user#turn1",
                "attributed_to": "SH-001"}},
        ]
        before = canon_hash(graph)
        graph = apply_ops(graph, bootstrap_ops)
        ledger.record_patch_applied(before, canon_hash(graph), bootstrap_ops)

        # 三个语义角色各一次真实 host-session 调用（失败带反馈重试，fresh session）
        graph = self._generate_phase(
            "specifier", lambda g: _phase1_prompt(REQUIREMENT),
            graph, run_dir, raw_dir, ledger)
        graph = self._generate_phase(
            "architect", lambda g: _phase2_prompt(REQUIREMENT, g),
            graph, run_dir, raw_dir, ledger)
        graph = self._generate_phase(
            "author", lambda g: _phase3_prompt(REQUIREMENT, g),
            graph, run_dir, raw_dir, ledger)

        graph_path = run_dir / "graph.json"
        graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=1),
                              encoding="utf-8")

        # 产物投影 + 一致性校验（域实现，真实落盘）
        proj = _run_design_script("project.py", graph_path)
        self.assertEqual(0, proj.returncode, proj.stdout + "\n" + proj.stderr)
        check = _run_design_script("check_artifacts.py", graph_path)
        self.assertEqual(0, check.returncode, check.stdout + "\n" + check.stderr)

        artifacts_dir = run_dir / "artifacts"
        expected = {
            "spec", "driver-set", "intent-brief", "option-A", "option-B",
            "decision-matrix", "adr", "design", "arch-doc", "work-breakdown",
        }
        found = {p.stem for p in artifacts_dir.glob("*.json")}
        self.assertEqual(expected, found)
        arts = {p.stem: json.loads(p.read_text(encoding="utf-8"))
                for p in artifacts_dir.glob("*.json")}

        # 断言最终产物来自真实模型 patch（不是占位/回显 token）
        need = _node(graph, "N-001")
        req = _node(graph, "R-001")
        adr = _node(graph, "A-001")
        self.assertEqual(REQUIREMENT, arts["spec"]["voices"][0]["text"])
        self.assertEqual(REQUIREMENT, arts["spec"]["goal"])
        self.assertEqual(need["statement"], arts["spec"]["needs"][0]["statement"])
        self.assertEqual(req["statement"], arts["spec"]["reqs"][0]["statement"])
        self.assertEqual(adr["decision"], arts["adr"]["adrs"][0]["decision"])
        self.assertEqual("O-001",
                         arts["decision-matrix"]["recommendation"]["option"])
        self.assertEqual(canon_hash(graph), arts["arch-doc"]["graph_hash"])
        self.assertIn("E-001", {e["id"] for e in arts["arch-doc"]["elements"]})
        self.assertIn("M-001", {m["id"] for m in arts["work-breakdown"]["milestones"]})

        # 台账：patch_applied 链 + model_called 真 provider/model + raw 文件一致
        rows = [json.loads(line) for line in
                ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual("run_started", rows[0]["event"])
        self.assertEqual("host-session", rows[0]["backend"])
        patches = [r for r in rows if r["event"] == "patch_applied"]
        self.assertEqual(4, len(patches), "bootstrap + 3 个语义阶段各一条 patch_applied")
        expected_before = canon_hash({
            "version": "1.0", "project": "design-e2e-live",
            "raw_requirement": REQUIREMENT, "goal": REQUIREMENT,
            "nodes": [], "edges": []})
        for row in patches:
            payload = row["payload"]
            self.assertEqual(expected_before, payload["graph_hash_before"])
            self.assertTrue(payload["ops"])
            expected_before = payload["graph_hash_after"]
        self.assertEqual(canon_hash(graph), expected_before)

        calls = [r for r in rows if r["event"] == "model_called"]
        self.assertGreaterEqual(len(calls), 3)
        for row in calls:
            payload = row["payload"]
            self.assertTrue(payload["session_id"])
            self.assertNotIn(payload["provider"], ("", "unknown", "fake"))
            self.assertNotIn(payload["model"], ("", "unknown", "fake"))
            raw_file = run_dir / payload["raw_ref"]
            self.assertTrue(raw_file.is_file() and raw_file.stat().st_size > 0)
            self.assertEqual(payload["raw_output_hash"],
                             sha256_text(raw_file.read_text(encoding="utf-8")))

        print("host-session E2E run dir: %s" % run_dir)
        print("artifacts: %s" % sorted(found))


class LiveLlmApiE2ETest(unittest.TestCase):
    """`llm-api` 后端真实 HTTP run（需 E2E_LLM_* 环境变量；缺 ⇒ fail 不 skip）。"""

    REQUIRED_ENV = ("E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL")

    def _env(self):
        missing = [k for k in self.REQUIRED_ENV if not os.environ.get(k)]
        if missing:
            self.fail(
                "真 E2E 需要真实 provider 配置（缺失环境变量：%s）；"
                "provider 不可用 ⇒ fail，不得 skip" % ", ".join(missing))
        env = {k: os.environ[k] for k in self.REQUIRED_ENV}
        for key in ("E2E_LLM_PROVIDER", "E2E_LLM_MODEL"):
            if env[key].strip().lower() in ("fake", "unknown"):
                self.fail("%s 不得为 fake / unknown：%r" % (key, env[key]))
        return env

    def test_real_llm_run_end_to_end(self):
        env = self._env()
        run_id = os.environ.get("E2E_RUN_ID") or (
            "e2e-live-%s-%d" % (time.strftime("%Y%m%dT%H%M%S"), os.getpid()))
        run_dir = RUNS_ROOT / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        ledger_path = run_dir / "events.jsonl"
        requirement = "Reply with exactly this token and nothing else: E2E_OK"

        result = run(RunOptions(
            ledger_path=ledger_path,
            backend="llm-api",
            backend_source="explicit",
            run_id=run_id,
            fragments=[requirement],
            backend_kwargs={
                "endpoint": env["E2E_LLM_ENDPOINT"],
                "api_key": env["E2E_LLM_API_KEY"],
                "provider": env["E2E_LLM_PROVIDER"],
                "model": env["E2E_LLM_MODEL"],
            },
        ))

        self.assertFalse(result["failed"], result.get("reason"))
        self.assertEqual("llm-api", result["backend"])
        self.assertEqual("explicit", result["backend_source"])
        self.assertFalse(result["degraded"])

        patch = result["patch"]
        self.assertIsInstance(patch, str)
        self.assertTrue(patch.strip(), "真实模型必须返回非空文本")
        self.assertIn("E2E_OK", patch)

        events = result["events"]
        self.assertEqual(
            ["capability_probe", "run_started", "model_called"],
            [e["event"] for e in events],
        )
        probe, started, called = events
        self.assertEqual("llm-api", probe["payload"]["probed_backend"])
        self.assertEqual("pass", probe["payload"]["result"])
        self.assertIn("call-shape", probe["payload"]["detail"])
        self.assertEqual("llm-api", started["backend"])
        self.assertEqual("explicit", started["backend_source"])
        self.assertEqual(env["E2E_LLM_PROVIDER"], called["payload"]["provider"])
        self.assertEqual(env["E2E_LLM_MODEL"], called["payload"]["model"])
        self.assertTrue(called["payload"]["session_id"])
        self.assertEqual(sha256_text(patch), called["payload"]["raw_output_hash"])

        rows = [json.loads(line) for line in
                ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(events, rows)
        self.assertTrue(all(r["run_id"] == run_id for r in rows))
        print("llm-api E2E ledger: %s" % ledger_path)


if __name__ == "__main__":
    unittest.main()
