# -*- coding: utf-8 -*-
"""E-004 session-guard：到点终止并拒绝应用内解锁

判据（来自 WorkOrder R-001）：
  1. 满 15 分钟会话终止
  2. 终止后需家长侧操作才能再次开始
设计不变量（来自 WorkOrder context）：
  - session-guard 不可被应用内任何路径绕过
"""
import time


class SessionGuard:
    LIMIT_MIN = 15

    def __init__(self, clock=time.monotonic, audit=None):
        self._clock = clock
        self._start = None
        self._terminated = False
        self._parent_unlocked = False
        self._audit = audit if audit is not None else []

    def start(self):
        if self._terminated and not self._parent_unlocked:
            raise PermissionError("会话已终止，需家长侧操作才能再次开始")
        self._start = self._clock()
        self._parent_unlocked = False
        self._audit.append("start@%d" % int(self._start))
        return True

    def elapsed_min(self):
        return 0.0 if self._start is None else (self._clock() - self._start) / 60.0

    def tick(self):
        """主循环每帧调用；到点即终止，且不可被应用内路径撤销"""
        if self._terminated:
            return False
        if self._start is not None and self.elapsed_min() >= self.LIMIT_MIN:
            self._terminated = True
            self._audit.append("terminated@%d" % int(self._clock()))
            return False
        return True

    def stop_by_app(self):
        raise PermissionError("应用内不得提供绕过或提前解锁的路径")

    def parent_unlock(self, token):
        if token != "PARENT":
            raise PermissionError("家长侧凭据无效")
        self._terminated = False
        self._parent_unlocked = True
        self._audit.append("parent_unlock")
        return True
