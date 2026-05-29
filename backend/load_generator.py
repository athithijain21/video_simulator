"""
load_generator.py
=================
OS Concept Demonstrated: Background Workload / Thread Starvation

Spawns daemon worker threads that execute CPU-busy loops. Each thread
registers itself with the scheduler as LOW priority, allowing us to
demonstrate scheduling, starvation, and the aging mechanism.
"""

from __future__ import annotations

import math
import threading
import time
from typing import List

from scheduler import GLOBAL_SCHEDULER, Priority, ThreadState


class _WorkerThread(threading.Thread):
    def __init__(self, name: str, stop_event: threading.Event) -> None:
        super().__init__(name=name, daemon=True)
        self._stop = stop_event
        GLOBAL_SCHEDULER.register(name, Priority.LOW)

    def run(self) -> None:
        GLOBAL_SCHEDULER.set_state(self.name, ThreadState.RUNNING)
        x = 0.0001
        while not self._stop.is_set():
            # CPU-busy loop
            for _ in range(5000):
                x = math.sqrt(x + 1.234) * 1.0001
            GLOBAL_SCHEDULER.tick_cpu(self.name, 0.001)
            time.sleep(0.005)
        GLOBAL_SCHEDULER.unregister(self.name)


class DummyLoadGenerator:
    """Manage a pool of dummy LOW-priority CPU workers."""

    def __init__(self) -> None:
        self._threads: List[_WorkerThread] = []
        self._stops: List[threading.Event] = []
        self._counter: int = 0
        self._lock = threading.Lock()

    def add_threads(self, n: int = 10) -> int:
        with self._lock:
            for _ in range(n):
                self._counter += 1
                stop = threading.Event()
                t = _WorkerThread(f"DummyLoad-{self._counter}", stop)
                self._stops.append(stop)
                self._threads.append(t)
                t.start()
            return len(self._threads)

    def remove_threads(self, n: int = 10) -> int:
        with self._lock:
            n = min(n, len(self._threads))
            for _ in range(n):
                stop = self._stops.pop()
                stop.set()
                self._threads.pop()
            return len(self._threads)

    def stop_all(self) -> None:
        with self._lock:
            for s in self._stops:
                s.set()
            self._stops.clear()
            self._threads.clear()

    def get_count(self) -> int:
        with self._lock:
            return len(self._threads)
