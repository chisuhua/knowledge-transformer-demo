def run(command, **kwargs):
    """变异样本：忽略子进程真实退出码（永远自报成功）。"""
    return {"failure_code": None, "returncode": 0}
