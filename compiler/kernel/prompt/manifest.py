"""Prompt 域 manifest 与内核块契约：schema、路径守卫、哈希、版本锁与生命周期解析。

字节级口径以 ``openspec/changes/compiler-prompt-layer/design.md`` §2/§4 为准。
"""
from __future__ import annotations

import json
import pathlib

from kernel.prompt.canonical import canonical_json_bytes, sha256_bytes, sha256_text
from kernel.prompt.errors import PromptError

META_CLOSED_SET = ("stage", "role", "instance", "variant", "run_id", "attempt")
STATUSES = ("draft", "active", "deprecated", "retired")
BINDING_FIELDS = ("domain", "stage", "role", "variant")
REQUIRED_FIELDS = (
    "scenario_id", "domain", "stage", "role", "status",
    "version", "meta_vars", "layers", "content_hash",
)
ALLOWED_SCENARIO_KEYS = set(REQUIRED_FIELDS) | {"variant"}
ALLOWED_LAYER_KEYS = ("role", "task")
ALLOWED_SUFFIXES = (".md", ".txt")

DOMAIN_MANIFEST_SCHEMA = "prompt-domain-manifest-v1"
DOMAIN_LOCK_SCHEMA = "prompt-domain-lock-v1"
KERNEL_MANIFEST_SCHEMA = "prompt-kernel-manifest-v1"
KERNEL_LOCK_SCHEMA = "prompt-kernel-lock-v1"

RUNTIME_ROOT_MSG = "不在运行时 manifest 根"
KERNEL_DIR = pathlib.Path(__file__).resolve().parent


def _fail(detail: str, code: str = "PROMPT_MANIFEST_INVALID"):
    raise PromptError(detail, code=code)


def _is_hash(value) -> bool:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        return False
    hexpart = value[len("sha256:"):]
    return len(hexpart) == 64 and all(c in "0123456789abcdef" for c in hexpart)


def block_text(path) -> str:
    """块文本读取规则：UTF-8 解码后只去尾随换行（不 strip 空格）。"""
    return pathlib.Path(path).read_text(encoding="utf-8").rstrip("\n")


def _check_layer_path(prompts_root: pathlib.Path, rel) -> pathlib.Path:
    if not isinstance(rel, str) or not rel:
        _fail("layer path missing")
    pure = pathlib.PurePosixPath(rel)
    if pure.is_absolute() or rel.startswith("/"):
        _fail("layer path must be relative")
    if any(part == ".." for part in pure.parts):
        _fail("layer path must not contain ..")
    root = pathlib.Path(prompts_root).resolve()
    target = root / pure
    if not target.is_file():
        _fail("layer file missing: " + rel)
    resolved = target.resolve()
    if resolved != root and root not in resolved.parents:
        _fail("layer path escapes prompts root")
    if resolved.suffix not in ALLOWED_SUFFIXES:
        _fail("layer suffix not allowed: " + rel)
    return resolved


def compute_content_hash(entry: dict, prompts_root: pathlib.Path) -> str:
    layers = {}
    for key in ALLOWED_LAYER_KEYS:
        item = entry["layers"][key]
        path = _check_layer_path(prompts_root, item["path"])
        layers[item["path"]] = sha256_bytes(path.read_bytes())
    material = {
        "scenario_id": entry["scenario_id"],
        "domain": entry["domain"],
        "stage": entry["stage"],
        "role": entry["role"],
        "variant": entry.get("variant", "default"),
        "version": entry["version"],
        "meta_vars": list(entry["meta_vars"]),
        "layers": layers,
    }
    return sha256_text(canonical_json_bytes(material).decode("utf-8"))


def validate_manifest(manifest: dict, prompts_root: pathlib.Path) -> list:
    """校验 manifest 并返回归一化条目列表（``variant`` 缺省补 ``default``）。"""
    if not isinstance(manifest, dict) or set(manifest) != {"schema", "scenarios"}:
        _fail("manifest top-level keys invalid")
    if manifest["schema"] != DOMAIN_MANIFEST_SCHEMA:
        _fail("manifest schema id invalid")
    scenarios = manifest["scenarios"]
    if not isinstance(scenarios, list) or not scenarios:
        _fail("scenarios must be a non-empty list")

    seen_pairs = set()
    seen_active = set()
    normalized = []
    for raw in scenarios:
        if not isinstance(raw, dict):
            _fail("scenario must be an object")
        entry = dict(raw)
        unknown = set(entry) - ALLOWED_SCENARIO_KEYS
        missing = set(REQUIRED_FIELDS) - set(entry)
        if unknown or missing:
            _fail("scenario keys invalid")
        entry.setdefault("variant", "default")

        for key in ("scenario_id", "domain", "stage", "role", "variant"):
            if not isinstance(entry[key], str) or not entry[key]:
                _fail("scenario string field invalid: " + key)
        if entry["status"] not in STATUSES:
            _fail("status invalid")
        version = entry["version"]
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            _fail("version must be int >= 1")

        meta_vars = entry["meta_vars"]
        if not isinstance(meta_vars, list):
            _fail("meta_vars must be a list")
        for name in meta_vars:
            if not isinstance(name, str) or name not in META_CLOSED_SET:
                _fail("meta_vars outside closed set")
        if len(set(meta_vars)) != len(meta_vars):
            _fail("meta_vars duplicated")

        layers = entry["layers"]
        if not isinstance(layers, dict) or set(layers) != set(ALLOWED_LAYER_KEYS):
            _fail("layers keys invalid")
        for key in ALLOWED_LAYER_KEYS:
            item = layers[key]
            if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
                _fail("layer item shape invalid")
            path = _check_layer_path(prompts_root, item["path"])
            if not _is_hash(item["sha256"]):
                _fail("layer sha256 shape invalid")
            if item["sha256"] != sha256_bytes(path.read_bytes()):
                _fail("layer sha256 mismatch: " + item["path"])

        pair = (entry["scenario_id"], version)
        if pair in seen_pairs:
            _fail("duplicate (scenario_id, version)")
        seen_pairs.add(pair)

        if entry["status"] == "active":
            binding = tuple(entry[f] for f in BINDING_FIELDS)
            if binding in seen_active:
                _fail("duplicate active binding key")
            seen_active.add(binding)

        if not _is_hash(entry["content_hash"]):
            _fail("content_hash shape invalid")
        if entry["content_hash"] != compute_content_hash(entry, prompts_root):
            _fail("content_hash mismatch")

        normalized.append(entry)
    return normalized


def load_manifest(path) -> dict:
    path = pathlib.Path(path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _fail("manifest unreadable")
    scenarios = validate_manifest(manifest, path.parent)
    return {"schema": manifest["schema"], "scenarios": scenarios}


# ── 版本锁 ────────────────────────────────────────────────────────────────────

def load_lockfile(prompts_root: pathlib.Path) -> dict:
    path = pathlib.Path(prompts_root) / "versions.lock.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _fail("lockfile unreadable")
    if (not isinstance(data, dict) or set(data) != {"schema", "entries"}
            or data["schema"] != DOMAIN_LOCK_SCHEMA or not isinstance(data["entries"], dict)):
        _fail("lockfile shape invalid")
    return data


def validate_lockfile(prompts_root: pathlib.Path, manifest: dict) -> None:
    lock = load_lockfile(prompts_root)
    entries = lock["entries"]
    wanted = {f'{e["scenario_id"]}@{e["version"]}': e["content_hash"]
              for e in manifest["scenarios"]}
    if set(entries) != set(wanted):
        _fail("lockfile keys mismatch manifest", "PROMPT_HASH_MISMATCH")
    for key, value in wanted.items():
        if entries.get(key) != value:
            _fail("lockfile hash mismatch: " + key, "PROMPT_HASH_MISMATCH")


# ── 运行时根与生命周期解析 ────────────────────────────────────────────────────

def runtime_manifest_paths(repo_root=None) -> list:
    root = pathlib.Path(repo_root) if repo_root else pathlib.Path(__file__).resolve().parents[3]
    return sorted(p.resolve() for p in (root / "compiler" / "domains").glob("*/prompts/manifest.json"))


def load_runtime_manifest(path, repo_root=None) -> dict:
    target = pathlib.Path(path).resolve()
    if target not in runtime_manifest_paths(repo_root):
        _fail(RUNTIME_ROOT_MSG + "：" + str(path), "PROMPT_PATH")
    manifest = load_manifest(target)
    domain = target.parent.parent.name
    for entry in manifest["scenarios"]:
        if entry["domain"] != domain:
            _fail("manifest domain mismatch")
    validate_lockfile(target.parent, manifest)
    return manifest


def resolve_scenario(path, scenario_id: str, version: int | None = None) -> dict:
    """只读查询：无 version 只返回唯一 active；带 version 精确返回（含 retired）。"""
    entries = [e for e in load_manifest(path)["scenarios"] if e["scenario_id"] == scenario_id]
    if version is None:
        entries = [e for e in entries if e["status"] == "active"]
    else:
        entries = [e for e in entries if e["version"] == version]
    if len(entries) != 1:
        _fail("scenario resolve failed: " + scenario_id, "PROMPT_RESOLVE")
    return entries[0]


def resolve_scenario_for_call(path, scenario_id: str,
                              version: int | None = None) -> tuple:
    """调用解析：无 version ⇒ active（active_default）；带 version ⇒ 非 retired（explicit_pin）。"""
    if version is None:
        return resolve_scenario(path, scenario_id), "active_default"
    entry = resolve_scenario(path, scenario_id, version=version)
    if entry["status"] == "retired":
        _fail("retired scenario cannot be resolved for call", "PROMPT_RESOLVE")
    return entry, "explicit_pin"


# ── 内核块 manifest / 版本锁 ─────────────────────────────────────────────────

def _read_kernel_manifest_obj() -> dict:
    path = KERNEL_DIR / "manifest.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _fail("kernel manifest unreadable")
    required = {"schema", "protocol_version", "protocol_hash", "protocol_block",
                "renderer_version", "renderer_hash", "renderer_source"}
    if not isinstance(data, dict) or set(data) != required:
        _fail("kernel manifest keys invalid")
    if data["schema"] != KERNEL_MANIFEST_SCHEMA:
        _fail("kernel manifest schema invalid")
    for key in ("protocol_version", "renderer_version"):
        value = data[key]
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            _fail("kernel manifest version invalid")
    for key in ("protocol_hash", "renderer_hash"):
        if not _is_hash(data[key]):
            _fail("kernel manifest hash shape invalid")
    return data


def _load_kernel_lock() -> dict:
    path = KERNEL_DIR / "versions.lock.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _fail("kernel lock unreadable")
    if (not isinstance(data, dict)
            or set(data) != {"schema", "protocol", "renderer"}
            or data["schema"] != KERNEL_LOCK_SCHEMA
            or not isinstance(data["protocol"], dict)
            or not isinstance(data["renderer"], dict)):
        _fail("kernel lock shape invalid")
    return data


def _check_kernel_relative(rel: str) -> pathlib.Path:
    if not isinstance(rel, str) or not rel or rel.startswith("/"):
        _fail("kernel asset path invalid")
    pure = pathlib.PurePosixPath(rel)
    if any(part == ".." for part in pure.parts):
        _fail("kernel asset path must not contain ..")
    root = KERNEL_DIR.resolve()
    target = root / pure
    if not target.is_file():
        _fail("kernel asset missing: " + rel)
    resolved = target.resolve()
    if resolved != root and root not in resolved.parents:
        _fail("kernel asset escapes module root")
    return resolved


def load_kernel_manifest() -> dict:
    """读内核块 manifest，并做重算校验 + 版本锁等式链校验。"""
    from kernel.prompt.renderer import compute_renderer_hash

    data = _read_kernel_manifest_obj()
    block_path = _check_kernel_relative(data["protocol_block"])
    actual_protocol = sha256_text(block_text(block_path))
    if actual_protocol != data["protocol_hash"]:
        _fail("protocol_hash mismatch", "PROMPT_HASH_MISMATCH")

    source_path = _check_kernel_relative(data["renderer_source"])
    canonical_path = _check_kernel_relative("canonical.py")
    actual_renderer = compute_renderer_hash(
        source_bytes=source_path.read_bytes(),
        canonical_bytes=canonical_path.read_bytes(),
        protocol_version=data["protocol_version"],
        protocol_hash=data["protocol_hash"],
        renderer_version=data["renderer_version"],
    )
    if actual_renderer != data["renderer_hash"]:
        _fail("renderer_hash mismatch", "PROMPT_HASH_MISMATCH")

    lock = _load_kernel_lock()
    if lock["protocol"].get(str(data["protocol_version"])) != data["protocol_hash"]:
        _fail("kernel lock protocol mismatch", "PROMPT_HASH_MISMATCH")
    if lock["renderer"].get(str(data["renderer_version"])) != data["renderer_hash"]:
        _fail("kernel lock renderer mismatch", "PROMPT_HASH_MISMATCH")
    return data


def kernel_block_text(manifest: dict | None = None) -> str:
    data = manifest or load_kernel_manifest()
    return block_text(_check_kernel_relative(data["protocol_block"]))


def load_template_blocks(prompts_root: pathlib.Path, entry: dict) -> dict:
    root = pathlib.Path(prompts_root)
    return {
        "role": block_text(root / entry["layers"]["role"]["path"]),
        "task": block_text(root / entry["layers"]["task"]["path"]),
    }
