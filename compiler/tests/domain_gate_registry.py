"""go-live 门禁的**按域参数表**与**磁盘发现**（ADR-compiler-002 决策一/二/三）。

落点纪律：本表落 `compiler/tests/` 侧（决策三）—— **不得**落 `compiler/domains/`：
`ADR-design-011` AC2(iv) 封堵「据 domains 数据返回门禁判定结果」，本表是**门禁判据**，
不是域声明数据。

表项字段（每域一行）：
  manifest           该域的 prompt manifest 路径（**登记项**：缺 ⇒ 该域未登记）
  projector          域上下文投影器模块路径（未声明 go-live 范围时缺省）
  allowlist          域读集 allowlist 路径（未声明 go-live 范围时缺省）
  known_node_types   该域的节点类型集合（校验该域 allowlist 的偏离登记）
  allowlist_criteria 该域的 allowlist 对齐判据（**各域自定义**）
  retry_producer     该域的失败项生产器路径
  retry_driver       该域的重试编排器路径（**登记但不消费**）
  retry_evidence     该域的端到端证据路径

纯函数 + 显式路径加载（内核守卫禁止 sys.path 注入）；无时钟 / 环境 / 随机。
"""
from __future__ import annotations

import pathlib

#: design 域的节点类型（迁移自 prompt_golive_gate.KNOWN_NODE_TYPES，口径不变）
DESIGN_NODE_TYPES = frozenset({
    "SH", "REQ", "ASSUME", "VOICE", "NEED", "DRIVER", "TENSION", "OPTION",
    "FINDING", "CHOICE", "ADR", "DESIGN", "EXT", "ELEM", "SCENARIO", "MS",
})

#: design 域的 allowlist 对齐判据（源方案 §6.3 的角色 × 节点类型读隔离矩阵）
DESIGN_ALLOWLIST_CRITERIA = {
    "required_roles": ("driver",),
    "required_types": {"specifier": ("VOICE",), "author": ("ADR", "DESIGN", "CHOICE")},
    "forbidden_types": {"architect": ("OPTION",)},
    "deviation_required_fields": ("approver", "landing", "machine_check"),
    "known_node_types": DESIGN_NODE_TYPES,
}

DOMAIN_TABLE = {
    "design": {
        "manifest": "compiler/domains/design/prompts/manifest.json",
        "projector": "workflow-transformer/design/prompt_projection.py",
        "allowlist": "compiler/domains/design/role_read_allowlist.json",
        "known_node_types": DESIGN_NODE_TYPES,
        "allowlist_criteria": DESIGN_ALLOWLIST_CRITERIA,
        "retry_producer": "workflow-transformer/design/failure_items.py",
        "retry_driver": "workflow-transformer/design/prompt_retry.py",
        "retry_evidence": "compiler/tests/fixtures/prompt_retry/evidence.json",
    },
    "plan": {"manifest": "compiler/domains/plan/prompts/manifest.json"},
    "exec": {"manifest": "compiler/domains/exec/prompts/manifest.json"},
}

DOMAINS_DIR = ("compiler", "domains")


def domain_entry(domain: str) -> dict:
    """某域的表项；未登记 ⇒ 空 dict。"""
    return DOMAIN_TABLE.get(domain, {})


def registered_domains() -> list:
    """登记在表的域名（排序）。"""
    return sorted(DOMAIN_TABLE)


def discover_domain_dirs(root) -> set:
    """磁盘上存在的**域包目录**名（含缺 manifest 的残缺域包）。"""
    base = pathlib.Path(root).joinpath(*DOMAINS_DIR)
    if not base.is_dir():
        return set()
    return {d.name for d in base.iterdir() if d.is_dir()}


def discover_manifest_domains(root) -> set:
    """磁盘上**有** `prompts/manifest.json` 的域名。"""
    base = pathlib.Path(root).joinpath(*DOMAINS_DIR)
    if not base.is_dir():
        return set()
    return {d.name for d in base.iterdir()
            if d.is_dir() and (d / "prompts" / "manifest.json").is_file()}


def _load_runtime_manifest(path, repo_root):
    """走内核运行时入口校验 manifest（路径在运行时根内 + domain == 目录名 + lockfile 等式链）。

    ⚠️ 不得裸 `json.loads`：那会放弃上面三项检查（决策二）。内核模块按**显式路径**加载
    （内核守卫禁止 sys.path 注入）。

    ⚠️ **kernel 包从「本模块所在仓库」解析**，不从 `repo_root` 解析 —— `repo_root` 是**被扫描的树**
    （可能是临时构造的），而 kernel 是**真实仓库的运行时实现**；从 `repo_root` 解析会在临时树上
    找不到 kernel（单模块运行时表现为 `No module named 'kernel.prompt'`）。
    """
    import importlib.util
    import sys

    kernel_dir = pathlib.Path(__file__).resolve().parents[1] / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = module
        spec.loader.exec_module(module)
    from kernel.prompt import load_runtime_manifest
    return load_runtime_manifest(path, repo_root=repo_root)


def reconciliation_violations(root, *, ignored_dirs=()) -> list:
    """双向对账：磁盘发现集 ∪ 登记表集 ⇒ 三类失配各自报违规（决策二）。

    三类：
      ① 未登记域 —— 磁盘有 `prompts/manifest.json`，表里没有
      ② 登记失效 —— 表项的 manifest 路径不存在 / 校验失败（domain 不符 / lockfile 不匹配）
      ③ 域包残缺 —— `compiler/domains/<d>/` 存在但无 `prompts/manifest.json`

    ⚠️ `ignored_dirs` **仅供测试注入**；生产路径不忽略任何目录（不得传非空值）。
    """
    root = pathlib.Path(root)
    registered = set(DOMAIN_TABLE)
    ignored = set(ignored_dirs)
    with_manifest = discover_manifest_domains(root) - ignored
    dirs = discover_domain_dirs(root) - ignored
    violations = []

    for domain in sorted(with_manifest - registered):
        violations.append(f"{domain}: 域包存在但未登记（未登记域）")

    for domain in sorted(registered):
        rel = DOMAIN_TABLE[domain].get("manifest")
        if not rel:
            continue
        path = root / rel
        if not path.is_file():
            violations.append(f"{domain}: 登记的 manifest 不存在（登记失效）: {rel}")
            continue
        try:
            _load_runtime_manifest(path, root)
        except Exception as exc:  # noqa: BLE001 - 任何校验失败都是登记失效
            violations.append(f"{domain}: 登记的 manifest 校验失败（登记失效）: {exc}")

    for domain in sorted(dirs - with_manifest):
        violations.append(f"{domain}: 域包目录存在但缺 prompts/manifest.json（域包残缺）")

    return violations
