"""一域一个独立子进程适配器（ADR-002 §五.3；design.md D12）。

`base.py` 是子进程边界（超时 / 输出上限 / 6 类错误码 / 环境隔离），
`design.py` 与 `knowledge.py` 只做原域命令包装。禁止在同进程内直接 import 两个域的同名模块。
"""
