"""
display_consumer.py
===================
OS Concept Demonstrated: Consumer Thread (Producer-Consumer)

ConsumerThread reads frames from the shared ring buffer at MEDIUM
priority and exposes the latest frame to API consumers (HTTP clients).
"""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, Optional

from ring_buffer import RingBuffer
from scheduler import GLOBAL_SCHEDULER, Priority, ThreadState
from sync_primitives import GLOBAL_MUTEX


class ConsumerThread(threading.Thread):
    """Display/consumer thread (MEDIUM priority)."""

    NAME = "ConsumerThread-Display"

    def __init__(self, buffer: RingBuffer) -> None:
        super().__init__(name=self.NAME, daemon=True)
        self.buffer = buffer
        self._stop_event = threading.Event()
        self._latest_frame: Optional[Dict[str, Any]] = None
        self._latest_lock = threading.Lock()
        self.frames_consumed: int = 0
        self.last_consumed_at: float = 0.0
        GLOBAL_SCHEDULER.register(self.NAME, Priority.MEDIUM)

    def stop(self) -> None:
        self._stop_event.set()
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.BLOCKED)

    def get_current_frame(self) -> Optional[Dict[str, Any]]:
        with self._latest_lock:
            return self._latest_frame

    def run(self) -> None:
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.RUNNING)
        while not self._stop_event.is_set():
            try:
                GLOBAL_MUTEX.acquire(timeout=0.1)
                try:
                    frame = self.buffer.consume()
                finally:
                    GLOBAL_MUTEX.release()

                if frame is not None:
                    with self._latest_lock:
                        self._latest_frame = frame
                    self.frames_consumed += 1
                    self.last_consumed_at = time.time()
                    GLOBAL_SCHEDULER.tick_cpu(self.NAME, 0.001)
                else:
                    GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.WAITING)
                    time.sleep(0.02)
                    GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.RUNNING)

                time.sleep(0.033)  # ~30fps consume rate
            except Exception:
                time.sleep(0.05)
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.BLOCKED)
