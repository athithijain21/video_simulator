"""
ring_buffer.py
==============
OS Concept Demonstrated: Bounded Buffer (Producer-Consumer Problem)

A fixed-size circular (ring) buffer is the classic shared resource used to
illustrate the bounded-buffer producer/consumer synchronization problem.
This implementation is thread-safe via a mutex (threading.Lock) and tracks
overflow events (dropped frames) so the frontend can visualize them.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional


class RingBuffer:
    """Thread-safe fixed-capacity circular buffer.

    Attributes:
        capacity: maximum number of slots in the buffer.
        head: write index (producer).
        tail: read index (consumer).
        count: number of currently occupied slots.
        dropped_frames: number of items dropped due to overflow.
    """

    def __init__(self, capacity: int = 30) -> None:
        self.capacity: int = capacity
        self._buffer: List[Optional[Any]] = [None] * capacity
        self.head: int = 0
        self.tail: int = 0
        self.count: int = 0
        self.dropped_frames: int = 0
        self._lock: threading.Lock = threading.Lock()
        self._mutex_enabled: bool = True  # Toggle for race-condition demo
        self.last_produced_at: float = 0.0
        self.last_consumed_at: float = 0.0

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def produce(self, item: Any) -> bool:
        """Insert an item. Drops oldest on overflow. Returns True on success."""
        if self._mutex_enabled:
            self._lock.acquire()
        try:
            if self.count == self.capacity:
                # Overflow: drop oldest by advancing tail
                self.tail = (self.tail + 1) % self.capacity
                self.count -= 1
                self.dropped_frames += 1
            self._buffer[self.head] = item
            self.head = (self.head + 1) % self.capacity
            self.count += 1
            self.last_produced_at = time.time()
            return True
        finally:
            if self._mutex_enabled:
                self._lock.release()

    def consume(self) -> Optional[Any]:
        """Remove and return the oldest item, or None if empty."""
        if self._mutex_enabled:
            self._lock.acquire()
        try:
            if self.count == 0:
                return None
            item = self._buffer[self.tail]
            self._buffer[self.tail] = None
            self.tail = (self.tail + 1) % self.capacity
            self.count -= 1
            self.last_consumed_at = time.time()
            return item
        finally:
            if self._mutex_enabled:
                self._lock.release()

    def peek_latest(self) -> Optional[Any]:
        """Return latest produced item without removing (for display)."""
        if self.count == 0:
            return None
        idx = (self.head - 1) % self.capacity
        return self._buffer[idx]

    def is_full(self) -> bool:
        return self.count == self.capacity

    def is_empty(self) -> bool:
        return self.count == 0

    def occupancy_percent(self) -> float:
        return round((self.count / self.capacity) * 100.0, 2)

    def set_mutex_enabled(self, enabled: bool) -> None:
        """Enable/disable mutex protection (used for race-condition demo)."""
        self._mutex_enabled = enabled

    def get_state(self) -> Dict[str, Any]:
        """Return a snapshot of the buffer state for the frontend."""
        slots = ["occupied" if self._buffer[i] is not None else "empty"
                 for i in range(self.capacity)]
        return {
            "capacity": self.capacity,
            "count": self.count,
            "head": self.head,
            "tail": self.tail,
            "occupancy_percent": self.occupancy_percent(),
            "dropped_frames": self.dropped_frames,
            "slots": slots,
            "mutex_enabled": self._mutex_enabled,
        }
