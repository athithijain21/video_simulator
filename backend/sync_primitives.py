"""
sync_primitives.py
==================
OS Concept Demonstrated: Process Synchronization

Implements wrapped synchronization primitives (Mutex, Binary Semaphore,
Counting Semaphore) with logging so that the frontend can visualize
acquire/release operations and current values in real time.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional


class _OperationLog:
    """Bounded log of recent sync operations for UI display."""

    def __init__(self, max_entries: int = 50) -> None:
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=max_entries)
        self._lock = threading.Lock()

    def record(self, op: str, thread_name: str, new_value: Any) -> None:
        with self._lock:
            self._entries.append({
                "timestamp": time.time(),
                "operation": op,
                "thread": thread_name,
                "value": new_value,
            })

    def recent(self, n: int = 5) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._entries)[-n:]


class MutexLock:
    """Mutual exclusion lock wrapping threading.Lock with logging."""

    def __init__(self, name: str = "mutex") -> None:
        self.name = name
        self._lock = threading.Lock()
        self._locked = False
        self._owner: Optional[str] = None
        self.acquisitions: int = 0
        self.log = _OperationLog()

    def acquire(self, timeout: Optional[float] = None) -> bool:
        acquired = self._lock.acquire(timeout=timeout if timeout else -1)
        if acquired:
            self._locked = True
            self._owner = threading.current_thread().name
            self.acquisitions += 1
            self.log.record("acquire", self._owner, "locked")
        return acquired

    def release(self) -> None:
        owner = self._owner or "unknown"
        self._locked = False
        self._owner = None
        try:
            self._lock.release()
        finally:
            self.log.record("release", owner, "unlocked")

    def is_locked(self) -> bool:
        return self._locked

    def get_state(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "locked": self._locked,
            "owner": self._owner,
            "acquisitions": self.acquisitions,
            "log": self.log.recent(5),
        }


class BinarySemaphore:
    """Binary semaphore (value is 0 or 1)."""

    def __init__(self, name: str = "binary_sem", initial: int = 1) -> None:
        assert initial in (0, 1)
        self.name = name
        self._value = initial
        self._cond = threading.Condition()
        self.log = _OperationLog()

    def wait(self) -> None:
        with self._cond:
            while self._value == 0:
                self._cond.wait()
            self._value = 0
            self.log.record("wait", threading.current_thread().name, self._value)

    def signal(self) -> None:
        with self._cond:
            self._value = 1
            self.log.record("signal", threading.current_thread().name, self._value)
            self._cond.notify()

    @property
    def current_value(self) -> int:
        return self._value

    def get_state(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": self._value,
            "log": self.log.recent(5),
        }


class CountingSemaphore:
    """Counting semaphore with N permits."""

    def __init__(self, name: str = "counting_sem", initial: int = 5) -> None:
        self.name = name
        self._value = initial
        self._max = initial
        self._cond = threading.Condition()
        self.log = _OperationLog()

    def wait(self) -> None:
        with self._cond:
            while self._value <= 0:
                self._cond.wait()
            self._value -= 1
            self.log.record("wait", threading.current_thread().name, self._value)

    def signal(self) -> None:
        with self._cond:
            self._value += 1
            self.log.record("signal", threading.current_thread().name, self._value)
            self._cond.notify()

    @property
    def current_value(self) -> int:
        return self._value

    def get_state(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": self._value,
            "max": self._max,
            "log": self.log.recent(5),
        }


# Module-level shared primitives used across the app
GLOBAL_MUTEX = MutexLock("buffer_mutex")
GLOBAL_BINARY_SEM = BinarySemaphore("frame_ready", initial=0)
GLOBAL_COUNTING_SEM = CountingSemaphore("empty_slots", initial=30)


def get_all_state() -> Dict[str, Any]:
    return {
        "mutex": GLOBAL_MUTEX.get_state(),
        "binary_semaphore": GLOBAL_BINARY_SEM.get_state(),
        "counting_semaphore": GLOBAL_COUNTING_SEM.get_state(),
    }
