"""go-live 门禁的 **design 域结论快照**（AC1 parity 的取值器）。

用法（同一份取值代码 ⇒ 在两个 commit 上跑 ⇒ 两次输出逐字节相等）：

```
python3 compiler/tests/gate_parity_snapshot.py [仓库根]
```

- 不给参数 ⇒ 取**本文件所在仓库**（`compiler/tests/` 的上两级）。
- 给参数 ⇒ 取该仓库根下的 `compiler/tests/prompt_golive_gate.py`（可指向另一棵树，
  用于「BASE 侧 vs HEAD 侧」对照）。

输出 = 稳定排序的 JSON（`sort_keys=True` ⇒ 键序不随实现变动而漂移）：

| 键 | 内容 |
|---|---|
| `domain_matrix` | `domain_matrix(ROOT, "design")` 的**五项前置取值** + **`reasons` / `detail` 文案** |
| `active_gate_violations` | `active_gate_violations(ROOT)` 的违规集合（排序） |

⚠️ **只读**：本模块不写任何文件、不改任何状态；可安全地对着任意一棵
只读 checkout 跑（BASE 侧那棵树没有本文件时，把本文件拷过去即可 —— 取值代码相同）。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent


def _load_gate(root: pathlib.Path):
    """加载目标树的门禁实现（显式路径加载：内核守卫禁止 sys.path 注入）。"""
    mod_path = root / "compiler" / "tests" / "prompt_golive_gate.py"
    spec = importlib.util.spec_from_file_location("prompt_golive_gate_snapshot", mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def snapshot(root: pathlib.Path) -> dict:
    """取某棵树的 design 域门禁结论快照。"""
    root = pathlib.Path(root).resolve()
    gate = _load_gate(root)
    matrix = gate.domain_matrix(root, "design")
    return {
        "domain_matrix": {
            "in_scope": matrix["in_scope"],
            "matrix": matrix["matrix"],
            "reasons": matrix["reasons"],
            "preconditions": matrix["preconditions"],
        },
        "active_gate_violations": sorted(gate.active_gate_violations(root)),
    }


def main(argv) -> int:
    root = pathlib.Path(argv[1]).resolve() if len(argv) > 1 else _HERE.parents[1]
    print(json.dumps(snapshot(root), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
