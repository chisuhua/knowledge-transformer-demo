"""go-live 门禁（机制真源 §5 前置 1–3 的 5 项机判）的实现（R5，tests 侧）。

机制真源 §5「前置依赖（go-live 前须完成）」列 3 条前置；本模块把它们拆成 5 项可机判项，
每项判定都**读取实际制品 / 源码状态**，不写死结论字面量：

| 前置 | 判据（读取对象） | 对应真源前置 |
|---|---|---|
| `k2_projector` | 域投影器模块存在且暴露 `project_prompt_context` | §5 #1 |
| `context_rendered_event` | 内核台账 `EVENT_NAMES` 含 `context_rendered` | §5 #1 |
| `runner_prompt_hash` | 内核 runner 源码存在 `prompt_hash` 写入语句 | §5 #1 |
| `failure_item_interface` | 域侧结构化失败项接口存在（`normalize_failure_items` + `filter_visible_failures`） | §5 #3 |
| `allowlist_alignment` | 域 read allowlist 满足 §5 #2 的补齐/收窄判据，且与源方案 §6.3 的偏离**逐角色登记**（批准人 + 落点 + 机判齐全、无陈旧条目） | §5 #2 |

门禁语义：**场景被标 `active` 的前提是该域全部适用前置为 `pass`**；未声明 go-live 的域
（plan/exec）矩阵记 `N/A`（附理由），且其场景同样不得标 `active`。
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import re

PRECONDITIONS = ("k2_projector", "context_rendered_event", "runner_prompt_hash",
                 "failure_item_interface", "allowlist_alignment")

#: 域 → 投影器 / 结构化失败项接口模块（相对仓库根）
DOMAIN_MODULES = {"design": "workflow-transformer/design/prompt_projection.py"}

#: 域 → read allowlist（相对仓库根）
DOMAIN_ALLOWLISTS = {"design": "compiler/domains/design/role_read_allowlist.json"}

#: 域 → prompt manifest（相对仓库根）
DOMAIN_MANIFESTS = {
    "design": "compiler/domains/design/prompts/manifest.json",
    "plan": "compiler/domains/plan/prompts/manifest.json",
    "exec": "compiler/domains/exec/prompts/manifest.json",
}

#: 本域已知节点类型（用于登记表的类型合法性校验）
KNOWN_NODE_TYPES = frozenset({
    "SH", "REQ", "ASSUME", "VOICE", "NEED", "DRIVER", "TENSION", "OPTION",
    "FINDING", "CHOICE", "ADR", "DESIGN", "EXT", "ELEM", "SCENARIO", "MS",
})

#: 机制真源 §5 #2 的补齐判据：必须存在的角色 + 必须包含的节点类型
ALLOWLIST_REQUIRED_ROLES = ("driver",)
ALLOWLIST_REQUIRED_TYPES = {
    "specifier": ("VOICE",),
    "author": ("ADR", "DESIGN", "CHOICE"),
}

#: 机制真源 §5 #2 的收窄判据：不得包含的节点类型
ALLOWLIST_FORBIDDEN_TYPES = {
    "architect": ("OPTION",),
}

#: 偏离登记必填字段
DEVIATION_REQUIRED_FIELDS = ("approver", "landing", "machine_check")


def _read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def _load_module(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(f"golive_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def kernel_event_names(root: pathlib.Path) -> set:
    """内核台账允许的事件名集合（解析 `EVENT_NAMES` 常量元组；注释不参与判定）。"""
    src = _read(root / "compiler" / "kernel" / "ledger.py")
    consts = dict(re.findall(r'^(EVENT_[A-Z_]+)\s*=\s*"([a-z_]+)"', src, re.M))
    match = re.search(r"EVENT_NAMES\s*=\s*\((.*?)\)", src, re.S)
    names = []
    if match:
        for line in match.group(1).splitlines():
            line = line.split("#", 1)[0]  # 注释里的名字不算登记项
            for token in line.split(","):
                token = token.strip()
                if token:
                    names.append(token)
    return {consts.get(n, n) for n in names}


def runner_writes_prompt_hash(root: pathlib.Path) -> bool:
    """runner 源码是否存在 `prompt_hash` 写入语句。"""
    src = _read(root / "compiler" / "kernel" / "runner.py")
    return bool(re.search(r"""\[\s*["']prompt_hash["']\s*\]\s*=""", src))


def check_allowlist_alignment(allow_path: pathlib.Path) -> dict:
    """校验 read allowlist：补齐/收窄判据 + 偏离登记完整性。

    返回 `{"violations": [...], "deviations": {role: entry}}`。
    """
    violations = []
    data = json.loads(_read(allow_path))
    scopes = data.get("read_scopes")
    if not isinstance(scopes, dict) or not scopes:
        return {"violations": ["read_scopes 缺失或为空"], "deviations": {}}
    for role in ALLOWLIST_REQUIRED_ROLES:
        if role not in scopes or not scopes[role]:
            violations.append(f"补齐失败：角色 {role} 缺失或读集为空")
    for role, types in ALLOWLIST_REQUIRED_TYPES.items():
        got = scopes.get(role) or []
        for t in types:
            if t not in got:
                violations.append(f"补齐失败：{role} 读集缺 {t}")
    for role, types in ALLOWLIST_FORBIDDEN_TYPES.items():
        got = scopes.get(role) or []
        for t in types:
            if t in got:
                violations.append(f"收窄失败：{role} 读集仍含 {t}")
    registry = ((data.get("_meta") or {}).get("read_isolation") or {}).get("roles")
    if not isinstance(registry, dict) or not registry:
        violations.append("偏离登记缺失：_meta.read_isolation.roles")
        return {"violations": violations, "deviations": {}}
    for role, types in scopes.items():
        entry = registry.get(role)
        if not isinstance(entry, dict):
            violations.append(f"偏离登记缺失：角色 {role} 无登记条目")
            continue
        expected = entry.get("expected_types")
        if not isinstance(expected, list) or not expected:
            violations.append(f"偏离登记无效：{role} 缺 expected_types")
            continue
        for t in expected:
            if t not in KNOWN_NODE_TYPES:
                violations.append(f"偏离登记无效：{role} 的 expected_types 含未知类型 {t}")
        actual = list(types)
        differs = sorted(set(expected)) != sorted(set(actual))
        status = entry.get("status")
        if differs:
            if status != "deviation":
                violations.append(f"偏离未登记：{role} 与源方案期望不一致但 status={status!r}")
            for field in DEVIATION_REQUIRED_FIELDS:
                if not str(entry.get(field, "")).strip():
                    violations.append(f"偏离登记缺字段：{role}.{field}")
        elif status == "deviation":
            violations.append(f"陈旧偏离条目：{role} 实际读集已与期望一致")
    for role in registry:
        if role not in scopes:
            violations.append(f"陈旧偏离条目：登记含不存在的角色 {role}")
    return {"violations": violations, "deviations": registry}


def evaluate_preconditions(root, domain: str) -> dict:
    """判定某域的 go-live 前置状态（读实际制品/源码）。"""
    root = pathlib.Path(root)
    out = {}
    mod_rel = DOMAIN_MODULES.get(domain)
    if mod_rel is None:
        out["k2_projector"] = {"state": "fail",
                               "detail": f"域 {domain} 未登记投影器（无 DOMAIN_MODULES 条目）"}
        out["failure_item_interface"] = {"state": "fail",
                                         "detail": f"域 {domain} 未登记结构化失败项接口"}
    else:
        mod_path = root / mod_rel
        if not mod_path.exists():
            out["k2_projector"] = {"state": "fail", "detail": f"投影器缺失：{mod_rel}"}
            out["failure_item_interface"] = {"state": "fail",
                                             "detail": f"结构化失败项接口模块缺失：{mod_rel}"}
        else:
            module = _load_module(mod_path)
            has_proj = hasattr(module, "project_prompt_context")
            out["k2_projector"] = {
                "state": "pass" if has_proj else "fail",
                "detail": (f"{mod_rel} 暴露 project_prompt_context" if has_proj
                           else f"{mod_rel} 未暴露 project_prompt_context")}
            has_iface = all(hasattr(module, n) for n in
                            ("normalize_failure_items", "filter_visible_failures"))
            out["failure_item_interface"] = _failure_interface_state(root, mod_rel, has_iface)
    events = kernel_event_names(root)
    out["context_rendered_event"] = {
        "state": "pass" if "context_rendered" in events else "fail",
        "detail": ("内核台账 EVENT_NAMES 含 context_rendered" if "context_rendered" in events
                   else "内核台账 EVENT_NAMES 缺 context_rendered")}
    writes = runner_writes_prompt_hash(root)
    out["runner_prompt_hash"] = {
        "state": "pass" if writes else "fail",
        "detail": "runner 存在 prompt_hash 写入语句" if writes
                  else "runner 未见 prompt_hash 写入语句"}
    allow_rel = DOMAIN_ALLOWLISTS.get(domain)
    if allow_rel is None:
        out["allowlist_alignment"] = {"state": "fail",
                                      "detail": f"域 {domain} 无 read allowlist（未声明 go-live）"}
    else:
        allow_path = root / allow_rel
        if not allow_path.exists():
            out["allowlist_alignment"] = {"state": "fail",
                                          "detail": f"read allowlist 缺失：{allow_rel}"}
        else:
            res = check_allowlist_alignment(allow_path)
            out["allowlist_alignment"] = {
                "state": "pass" if not res["violations"] else "fail",
                "detail": ("补齐/收窄判据满足 + 偏离登记完整" if not res["violations"]
                           else "; ".join(res["violations"]))}
    return out


#: 失败项生产器与其编排器（域侧；R5 的「真实调用点」判据对象）
RETRY_PRODUCER = "workflow-transformer/design/failure_items.py"
RETRY_DRIVER = "workflow-transformer/design/prompt_retry.py"
#: 端到端证据产物（R5 的「证据存在且新鲜」判据对象）
RETRY_EVIDENCE = "compiler/tests/fixtures/prompt_retry/evidence.json"


def _calls_function(tree, func_name):
    """AST 级：是否存在对该函数的**真实调用**（注释 / 字符串不算）。"""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == func_name:
            return True
        if isinstance(func, ast.Name) and func.id == func_name:
            return True
    return False


def _non_test_call_sites(root, func_name, *, exclude=()):
    """调用了该函数的**非 tests** 源文件（产品入口判据：不是只被测试调用）。

    ⚠️ 必须是**真实调用**（AST `Call` 节点）⇒ 在注释里写一行函数名不算数
    （否则该判据可被一行注释平凡满足）。
    """
    hits = []
    for base in ("workflow-transformer", "compiler"):
        base_dir = root / base
        if not base_dir.exists():
            continue
        for path in base_dir.rglob("*.py"):
            parts = path.parts
            if "tests" in parts or path.name.startswith("test_"):
                continue
            rel = str(path.relative_to(root))
            if rel in exclude:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (OSError, SyntaxError):
                continue
            if _calls_function(tree, func_name):
                hits.append(rel)
    return hits


def evidence_source_digest(path):
    """证据源文件的哈希（**统一口径**，写端与读端必须同源）。

    ⚠️ 域 prompt manifest 的**状态字段不参与哈希**（机制真源 §4：`status` 不参与
    `content_hash`）⇒ 场景 draft↔active 的状态迁移不应把证据判成陈旧。
    """
    import hashlib
    path = pathlib.Path(path)
    if path.name == "manifest.json" and path.parent.name == "prompts":
        data = json.loads(path.read_text(encoding="utf-8"))
        for scenario in data.get("scenarios", []):
            scenario.pop("status", None)
        payload = json.dumps(data, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _evidence_state(root):
    """证据产物状态：missing / stale / fresh（新鲜度 = 记录的源文件哈希仍匹配）。"""
    ev_path = root / RETRY_EVIDENCE
    if not ev_path.exists():
        return "missing", f"证据产物缺失（{RETRY_EVIDENCE}）"
    try:
        data = json.loads(ev_path.read_text(encoding="utf-8"))
    except ValueError:
        return "stale", "证据产物不可解析"
    recorded = data.get("source_sha256") or {}
    if not recorded:
        return "stale", "证据产物未记录源文件哈希"
    for rel, digest in recorded.items():
        target = root / rel
        if not target.exists():
            return "stale", f"证据引用的源文件缺失：{rel}"
        actual = evidence_source_digest(target)
        if actual != digest:
            return "stale", f"证据已陈旧（源文件变更）：{rel}"
    return "fresh", "证据新鲜"


def _failure_interface_state(root, mod_rel, has_iface):
    """R5 三项判定：接口暴露 + 生产者真实调用点 + 端到端证据（存在且新鲜）。"""
    root = pathlib.Path(root)
    missing = []
    if not has_iface:
        missing.append(f"接口（{mod_rel} 未暴露 normalize_failure_items/filter_visible_failures）")
    producer_path = root / RETRY_PRODUCER
    call_sites = []
    if not producer_path.exists():
        missing.append(f"生产器缺失（{RETRY_PRODUCER}）")
    else:
        call_sites = _non_test_call_sites(root, "produce_failure_items",
                                          exclude=(RETRY_PRODUCER,))
        if not call_sites:
            missing.append("生产器无产品调用点（只被测试调用或无人调用）")
    ev_state, ev_detail = _evidence_state(root)
    if ev_state != "fresh":
        missing.append(f"证据（{ev_detail}）")
    if missing:
        return {"state": "fail", "detail": "缺 " + "；".join(missing)}
    return {"state": "pass",
            "detail": f"接口暴露 + 调用点 {call_sites[:2]} + 证据新鲜"}


def retry_status(root, domain):
    """由证据派生挡 2 状态（enabled / N/A）；不写字面量、不读 .rddf/state。"""
    state, _ = _evidence_state(pathlib.Path(root))
    return "enabled" if state == "fresh" else "N/A"


def in_golive_scope(domain: str) -> bool:
    """该域是否进入 go-live 前置评估范围（design 已声明；plan/exec 未声明）。"""
    return domain in DOMAIN_MODULES and domain in DOMAIN_ALLOWLISTS

def domain_matrix(root, domain: str) -> dict:
    """某域的 go-live 前置矩阵（pass/fail/N/A + 理由）。"""
    pre = evaluate_preconditions(root, domain)
    scoped = in_golive_scope(domain)
    matrix = {}
    reasons = {}
    for name in PRECONDITIONS:
        info = pre[name]
        if not scoped:
            matrix[name] = "N/A"
            reasons[name] = f"域 {domain} 未声明 go-live（不在 GOLIVE 评估范围）"
        else:
            matrix[name] = "pass" if info["state"] == "pass" else "fail"
            reasons[name] = info["detail"]
    return {"domain": domain, "in_scope": scoped, "preconditions": pre,
            "matrix": matrix, "reasons": reasons}


def active_gate_violations(root) -> list:
    """任何被标 `active` 的场景，其域的全部适用前置必须为 pass。"""
    root = pathlib.Path(root)
    violations = []
    for domain, rel in DOMAIN_MANIFESTS.items():
        manifest_path = root / rel
        if not manifest_path.exists():
            continue
        manifest = json.loads(_read(manifest_path))
        for scenario in manifest.get("scenarios", []):
            if scenario.get("status") != "active":
                continue
            pre = evaluate_preconditions(root, domain)
            failing = [name for name in PRECONDITIONS if pre[name]["state"] != "pass"]
            if failing:
                violations.append(
                    f"{domain}/{scenario.get('scenario_id')}: 标 active 但前置未满足 -> {failing}")
    return violations
