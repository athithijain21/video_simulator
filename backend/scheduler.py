"""
scheduler.py
============
OS Concept Demonstrated: CPU Scheduling (Priority + Round-Robin + Aging)

A simulated priority scheduler that tracks registered threads, their
priority levels, state, CPU time, wait time, and context switches.
Implements round-robin within a priority level and starvation prevention
via aging (LOW priority threads are promoted to MEDIUM after waiting > 5s).
"""

from __future__ import annotations

import threading
import time
from enum import IntEnum
from typing import Any, Dict, List, Optional


class Priority(IntEnum):
    HIGH = 0
    MEDIUM = 1
    LOW = 2


class ThreadState:
    RUNNING = "running"
    WAITING = "waiting"
    BLOCKED = "blocked"


class _ManagedThread:
    """Bookkeeping wrapper for a registered thread."""

    def __init__(self, name: str, priority: Priority) -> None:
        self.name = name
        self.priority: Priority = priority
        self.original_priority: Priority = priority
        self.state: str = ThreadState.WAITING
        self.cpu_time: float = 0.0
        self.wait_time: float = 0.0
        self.context_switches: int = 0
        self.last_run_at: float = time.time()
        self.last_state_change: float = time.time()
        self.promoted: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "priority": int(self.priority),
            "priority_label": self.priority.name,
            "original_priority": self.original_priority.name,
            "state": self.state,
            "cpu_time": round(self.cpu_time, 2),
            "wait_time": round(self.wait_time, 2),
            "context_switches": self.context_switches,
            "promoted": self.promoted,
        }


class PriorityScheduler:
    """Priority scheduler with round-robin and aging-based promotion."""

    AGING_THRESHOLD_SEC = 5.0

    def __init__(self) -> None:
        self._threads: Dict[str, _ManagedThread] = {}
        self._lock = threading.Lock()
        self._enabled = True
        self._aging_thread = threading.Thread(target=self._aging_loop, daemon=True)
        self._stop_event = threading.Event()
        self._aging_thread.start()

    # -- registration ---------------------------------------------------
    def register(self, name: str, priority: Priority) -> None:
        with self._lock:
            if name in self._threads:
                return
            self._threads[name] = _ManagedThread(name, priority)

    def unregister(self, name: str) -> None:
        with self._lock:
            self._threads.pop(name, None)

    # -- state updates --------------------------------------------------
    def set_state(self, name: str, state: str) -> None:
        with self._lock:
            t = self._threads.get(name)
            if not t:
                return
            now = time.time()
            elapsed = now - t.last_state_change
            if t.state == ThreadState.RUNNING:
                t.cpu_time += elapsed
            else:
                t.wait_time += elapsed
            if state != t.state:
                t.context_switches += 1
            t.state = state
            t.last_state_change = now

    def tick_cpu(self, name: str, seconds: float) -> None:
        with self._lock:
            t = self._threads.get(name)
            if t:
                t.cpu_time += seconds

    def set_priority(self, name: str, priority: Priority) -> None:
        with self._lock:
            t = self._threads.get(name)
            if t:
                t.priority = priority

    def reset_priority(self, name: str) -> None:
        with self._lock:
            t = self._threads.get(name)
            if t:
                t.priority = t.original_priority
                t.promoted = False

    # -- aging ----------------------------------------------------------
    def _aging_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                with self._lock:
                    now = time.time()
                    for t in self._threads.values():
                        if (t.priority == Priority.LOW
                                and t.state == ThreadState.WAITING
                                and (now - t.last_state_change) > self.AGING_THRESHOLD_SEC
                                and not t.promoted):
                            t.priority = Priority.MEDIUM
                            t.promoted = True
            except Exception:
                pass
            self._stop_event.wait(1.0)

    def shutdown(self) -> None:
        self._stop_event.set()

    # -- snapshots ------------------------------------------------------
    def get_queue_snapshot(self) -> Dict[str, List[Dict[str, Any]]]:
        with self._lock:
            queues: Dict[str, List[Dict[str, Any]]] = {
                "HIGH": [], "MEDIUM": [], "LOW": []
            }
            now = time.time()
            for t in self._threads.values():
                d = t.to_dict()
                if t.state == ThreadState.WAITING:
                    d["current_wait"] = round(now - t.last_state_change, 2)
                else:
                    d["current_wait"] = 0
                queues[t.priority.name].append(d)
            # Round robin sorting within a lane: longest wait first
            for k in queues:
                queues[k].sort(key=lambda x: -x["current_wait"])
            return queues

    def get_all_threads(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [t.to_dict() for t in self._threads.values()]

    def get_active_count(self) -> int:
        with self._lock:
            return len(self._threads)


# Module-level shared scheduler
GLOBAL_SCHEDULER = PriorityScheduler()
