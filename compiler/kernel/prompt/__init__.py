"""Prompt 制品层内核部分（``ADR-compiler-001``）。

域无关的 public API：manifest 装载/校验、生命周期解析、确定性渲染与哈希工具。
"""
from __future__ import annotations

from dataclasses import dataclass

from kernel.prompt.canonical import canonical_json_bytes, sha256_bytes, sha256_text
from kernel.prompt.errors import PromptError
from kernel.prompt.manifest import (
    compute_content_hash,
    kernel_block_text,
    load_kernel_manifest,
    load_lockfile,
    load_manifest,
    load_runtime_manifest,
    load_template_blocks,
    resolve_scenario,
    resolve_scenario_for_call,
    runtime_manifest_paths,
    validate_lockfile,
    validate_manifest,
)
from kernel.prompt.renderer import (
    RenderResult,
    compute_renderer_hash,
    filter_structured_failures,
    render_prompt,
)


@dataclass(frozen=True)
class PromptCall:
    """一次角色调用的 prompt 配置（runner 经 ``RunOptions.prompt`` 消费）。"""

    domain: str
    scenario_id: str
    stage: str
    role: str
    instance: str
    variant: str = "default"
    attempt: int = 1
    version: int | None = None
    k2: str = ""
    k3: tuple = ()


__all__ = [
    "PromptCall",
    "PromptError",
    "RenderResult",
    "canonical_json_bytes",
    "compute_content_hash",
    "compute_renderer_hash",
    "filter_structured_failures",
    "kernel_block_text",
    "load_kernel_manifest",
    "load_lockfile",
    "load_manifest",
    "load_runtime_manifest",
    "load_template_blocks",
    "render_prompt",
    "resolve_scenario",
    "resolve_scenario_for_call",
    "runtime_manifest_paths",
    "sha256_bytes",
    "sha256_text",
    "validate_lockfile",
    "validate_manifest",
]
