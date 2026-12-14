"""后端适配层（ADR-002 §3 的白名单目录）。

⚠️ 本目录是**唯一**允许出现宿主 SDK / CLI / HTTP 调用形态的地方（AC-B5）：
`compiler/` 其余部分对宿主的任何调用（import / subprocess / HTTP）均为违规。
⚠️ 本目录**只放宿主相关调用**；协议与状态机留在 `compiler/kernel/` 其余部分。
"""
