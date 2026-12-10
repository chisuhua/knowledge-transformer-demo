# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, ".")
from session_guard import SessionGuard


class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t
    def advance_min(self, m): self.t += m * 60


def run():
    ok = True
    c = FakeClock(); g = SessionGuard(clock=c)
    g.start()
    c.advance_min(14); alive = g.tick()
    c.advance_min(1); dead = g.tick()
    print("[C1] 14min alive=%s | 15min alive=%s" % (alive, dead))
    ok &= (alive is True and dead is False)
    try:
        g.start(); print("[C2] 终止后可直接重开 -> FAIL"); ok = False
    except PermissionError as e:
        print("[C2] 重开被拒: %s" % e)
    try:
        g.stop_by_app(); print("[C3] 存在应用内绕过 -> FAIL"); ok = False
    except PermissionError as e:
        print("[C3] 无绕过路径: %s" % e)
    g.parent_unlock("PARENT")
    print("[C4] 家长解锁后可重开: %s" % g.start())
    print("[AUDIT] %s" % " ".join(g._audit))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run())
