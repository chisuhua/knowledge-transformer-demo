import sys
sys.path.insert(0, ".")
from session_guard import SessionGuard

class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t
    def advance_min(self, m): self.t += m * 60

# 第一次进程：跑满 15 分钟，被终止
c1 = FakeClock(); g1 = SessionGuard(clock=c1)
g1.start(); c1.advance_min(15); g1.tick()
print("[T1] 原进程已终止:", not g1.tick())

# 模拟应用重启：新实例、同一时钟
g2 = SessionGuard(clock=c1)
try:
    g2.start()
    print("[T2] 重启后可直接开始会话 -> 终止状态未持久化（绕过成功）")
except PermissionError:
    print("[T2] 重启后仍被拦截")
