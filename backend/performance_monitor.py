"""
performance_monitor.py
======================
OS Concept Demonstrated: Performance Monitoring

A daemon thread that periodically samples system metrics (CPU, RAM,
thread count) and pipeline metrics (FPS, buffer occupancy, dropped
frames) for visualization on the frontend.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, Optional

import psutil

from ring_buffer import RingBuffer
from scheduler import GLOBAL_SCHEDULER


class PerformanceMonitor(threading.Thread):
    NAME = "PerformanceMonitor"

    def __init__(self, buffer: RingBuffer, producer=None, consumer=None,
                 interval: float = 0.5) -> None:
        super().__init__(name=self.NAME, daemon=True)
        self.buffer = buffer
        self.producer = producer
        self.consumer = consumer
        self.interval = interval
        self._stop = threading.Event()
        self._metrics: Dict[str, Any] = {
            "cpu_percent": 0.0,
            "ram_percent": 0.0,
            "fps": 0.0,
            "buffer_occupancy_percent": 0.0,
            "dropped_frames": 0,
            "active_thread_count": 0,
            "frames_produced": 0,
            "frames_consumed": 0,
            "timestamp": time.time(),
        }
        self._lock = threading.Lock()

    def stop(self) -> None:
        self._stop.set()

    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._metrics)

    def run(self) -> None:
        # Prime psutil
        try:
            psutil.cpu_percent(interval=None)
        except Exception:
            pass
        while not self._stop.is_set():
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                with self._lock:
                    self._metrics.update({
                        "cpu_percent": cpu,
                        "ram_percent": ram,
                        "fps": round(self.producer.last_fps, 2) if self.producer else 0.0,
                        "buffer_occupancy_percent": self.buffer.occupancy_percent(),
                        "dropped_frames": self.buffer.dropped_frames,
                        "active_thread_count": GLOBAL_SCHEDULER.get_active_count(),
                        "frames_produced": self.producer.frames_produced if self.producer else 0,
                        "frames_consumed": self.consumer.frames_consumed if self.consumer else 0,
                        "timestamp": time.time(),
                    })
            except Exception:
                pass
            self._stop.wait(self.interval)
