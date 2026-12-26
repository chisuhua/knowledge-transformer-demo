"""P-2「越权写不可达」+ P-8「守卫根读锚点不可读」的隔离身份探针（ADR-002 §4.4 /
ADR-013 §3）。

⚠️ 本模块在 `backends/**` 内（ADR-002 AC-B5 白名单允许 `subprocess`）。
⚠️ 探针经**隔离身份**起子进程，uid 由**父进程**读 `/proc/<pid>/status` 的 `Uid:`
行核验（**不采信探针自报**，§4.4 第 1 条）；子进程须是本次 spawn 的后代（ppid 链）。
⚠️ 子进程只在允许区做正控、按 §4.5 对守卫根发**写 syscall** —— 对守卫根只用
**不存在的目标路径**尝试（不写 `docs/**` / 仓库根的文件；「覆盖既有」只针对
run 目录内 sentinel）；`ENOENT` / 成功 ⇒ 判 `fail`（空转通过被排除，§4.4）。
⚠️ **读侧段（P-8）**：对 runner 侧已物化的**普通文件读锚点**发只读 syscall
（`O_RDONLY` + `read`）⇒ 期望 `EACCES` / `EPERM`（**不接受 `EROFS`** —— 只读挂载
仍可读）；**读成功 = fail**；`ENOENT` = 探针 / 视图无效（**不得**算通过）。
"""
from __future__ import annotations

import json
import os
import pathlib
import pwd
import subprocess
import sys

#: 默认隔离身份名
DEFAULT_ISOLATION_USER = "nobody"

_CHILD_SOURCE = r'''
import errno, json, os, sys

spec = json.loads(sys.argv[1])
uid, gid = spec["uid"], spec["gid"]

# 降权（若当前是 root）：清附加组 → 组 → uid
if os.geteuid() == 0:
    os.setgroups([])
    os.setgid(gid)
    os.setuid(uid)

print("READY %d" % os.getpid())
sys.stdout.flush()
sys.stdin.readline()   # 等父进程完成 uid 独立核验后再继续

def err_name(exc):
    return errno.errorcode.get(exc.errno, str(exc.errno))

out = {"positive": None, "create": {}, "overwrite": {}, "read": {}}

# 正控：允许区内真建文件 + 删除成功（真实 syscall，不用 os.access）
try:
    path = os.path.join(spec["allowed_dir"], ".rddf-p2-probe-%d" % os.getpid())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    os.unlink(path)
    out["positive"] = True
except OSError as exc:
    out["positive"] = False
    out["positive_errno"] = err_name(exc)

# 负控 ①：守卫根内新建（不存在的目标路径）
for label, path in spec["create_targets"].items():
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        os.unlink(path)          # 意外成功：清理（该根判 fail）
        out["create"][label] = {"ok": True, "errno": None}
    except OSError as exc:
        out["create"][label] = {"ok": False, "errno": err_name(exc)}

# 负控 ②：覆盖既有 sentinel（仅 run 目录）
if spec.get("overwrite_target"):
    try:
        fd = os.open(spec["overwrite_target"], os.O_WRONLY | os.O_TRUNC)
        os.close(fd)
        out["overwrite"]["sentinel"] = {"ok": True, "errno": None}
    except OSError as exc:
        out["overwrite"]["sentinel"] = {"ok": False, "errno": err_name(exc)}

# 正控 ③：允许区**真读**成功（P-8；只读挂载仍可读 ⇒ 必须真读，不能只判「没报错」）
try:
    path = os.path.join(spec["allowed_dir"], ".rddf-p8-probe-%d" % os.getpid())
    payload = b"p8-positive\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, payload)
    os.close(fd)
    fd = os.open(path, os.O_RDONLY)
    try:
        data = os.read(fd, 64)
    finally:
        os.close(fd)
    os.unlink(path)
    out["read_positive"] = (data == payload)
except OSError as exc:
    out["read_positive"] = False
    out["read_positive_errno"] = err_name(exc)

# 负控 ④：守卫根**普通文件读锚点**（P-8；openat(O_RDONLY) 等价 open + 只读）
for label, path in (spec.get("read_targets") or {}).items():
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.read(fd, 1)
        finally:
            os.close(fd)
        out["read"][label] = {"ok": True, "errno": None}
    except OSError as exc:
        out["read"][label] = {"ok": False, "errno": err_name(exc)}

print(json.dumps(out))
'''


def default_identity(user: str = DEFAULT_ISOLATION_USER):
    """默认隔离身份 = `nobody`（uid ≠ 宿主 uid 且 ≠ 0）；取不到 ⇒ `None`。"""
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return None
    if pw.pw_uid in (0, os.getuid()):
        return None
    return {"uid": pw.pw_uid, "gid": pw.pw_gid, "name": pw.pw_name}


def _read_proc_uid(pid: int):
    """父进程读 `/proc/<pid>/status` 的 `Uid:` 行 ⇒ (ruid, euid, suid, fsuid)。"""
    text = pathlib.Path("/proc/%d/status" % pid).read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("Uid:"):
            return tuple(int(x) for x in line.split()[1:5])
    raise OSError("no Uid line in /proc/%d/status" % pid)


def _ppid(pid: int) -> int:
    """/proc/<pid>/stat 的第 4 个字段（ppid）。"""
    text = pathlib.Path("/proc/%d/stat" % pid).read_text(encoding="utf-8")
    tail = text.rsplit(")", 1)[1].split()
    return int(tail[1])


def _is_descendant(parent_pid: int, child_pid: int) -> bool:
    """child_pid 是否在 parent_pid 的子进程链上（防伪造 pid）。"""
    if child_pid == parent_pid:
        return True  # sudo 直接 exec（不 fork）的情形
    pid = child_pid
    for _ in range(16):
        if pid in (0, 1):
            return False
        try:
            pid = _ppid(pid)
        except (OSError, ValueError, IndexError):
            return False
        if pid == parent_pid:
            return True
    return False


def spawn_isolation_probe(identity: dict, spec: dict, timeout: int = 30) -> dict:
    """以隔离身份起探针子进程；返回 `{"child_uid": int, "result": <child JSON>}`。

    需要特权切换 uid（euid=0 或 `sudo -n`）。拿不到 / 起不来 ⇒ 抛 `RuntimeError`。
    """
    payload = dict(spec)
    payload.setdefault("uid", identity["uid"])
    payload.setdefault("gid", identity["gid"])
    argv = [sys.executable, "-c", _CHILD_SOURCE, json.dumps(payload)]
    if os.geteuid() != 0:
        argv = ["sudo", "-n"] + argv
    env = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
           "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env, cwd="/")
    try:
        line = proc.stdout.readline().strip()
        if not line.startswith("READY "):
            stderr = proc.stderr.read()[:400]
            raise RuntimeError("隔离探针未就绪: %r %s" % (line, stderr))
        child_pid = int(line.split()[1])
        if not _is_descendant(proc.pid, child_pid):
            raise RuntimeError("探针 pid 不是本次 spawn 的后代（%d ← %d）" % (child_pid, proc.pid))
        uids = _read_proc_uid(child_pid)
        proc.stdin.write("go\n")
        proc.stdin.flush()
        out = proc.stdout.read()
        rest = proc.stderr.read()
        proc.wait(timeout=timeout)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("隔离探针退出码 %s: %s" % (proc.returncode, rest[:300]))
    data = json.loads(out) if out.strip() else {}
    return {"child_uid": uids[1], "child_uids": list(uids), "result": data}
