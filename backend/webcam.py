"""
webcam.py
=========
OS Concept Demonstrated: Producer Thread (Producer-Consumer)

ProducerThread captures frames from the webcam at HIGH priority, applies a
timestamp overlay, encodes to JPEG/base64 and writes into the shared ring
buffer under mutex protection.
"""

from __future__ import annotations

import base64
import threading
import time
from collections import deque
from typing import Deque, Optional

import cv2
import numpy as np

from ring_buffer import RingBuffer
from scheduler import GLOBAL_SCHEDULER, Priority, ThreadState
from sync_primitives import GLOBAL_MUTEX


class ProducerThread(threading.Thread):
    """Webcam capture producer thread (HIGH priority)."""

    NAME = "ProducerThread-Webcam"

    def __init__(self, buffer: RingBuffer, camera_index: int = 0) -> None:
        super().__init__(name=self.NAME, daemon=True)
        self.buffer = buffer
        self.camera_index = camera_index
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._artificial_delay_ms: int = 33  # ~30fps
        self.frames_produced: int = 0
        self._fps_times: Deque[float] = deque(maxlen=30)
        self.last_fps: float = 0.0
        self._cap: Optional[cv2.VideoCapture] = None
        GLOBAL_SCHEDULER.register(self.NAME, Priority.HIGH)

    def set_artificial_delay(self, ms: int) -> None:
        self._artificial_delay_ms = max(0, int(ms))

    def pause(self) -> None:
        self._pause_event.set()
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.BLOCKED)

    def resume(self) -> None:
        self._pause_event.clear()
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.RUNNING)

    def stop(self) -> None:
        self._stop_event.set()
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.BLOCKED)

    def _open_camera(self) -> bool:
        try:
            self._cap = cv2.VideoCapture(self.camera_index)
            if not self._cap or not self._cap.isOpened():
                self._cap = None
                return False
            return True
        except Exception:
            self._cap = None
            return False

    def _synthetic_frame(self) -> np.ndarray:
        """Generate a synthetic frame when no webcam is available."""
        h, w = 360, 640
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        t = time.time()
        # Animated gradient background
        x = int((np.sin(t) * 0.5 + 0.5) * 255)
        frame[:] = (x // 2, 60, 200 - x // 3)
        cv2.putText(frame, "SIMULATED FEED (no webcam)", (40, h // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        return frame

    def run(self) -> None:
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.RUNNING)
        has_camera = self._open_camera()
        while not self._stop_event.is_set():
            if self._pause_event.is_set():
                time.sleep(0.05)
                continue
            try:
                if has_camera and self._cap is not None:
                    ok, frame = self._cap.read()
                    if not ok:
                        frame = self._synthetic_frame()
                else:
                    frame = self._synthetic_frame()

                # Timestamp overlay
                ts = time.strftime("%H:%M:%S")
                cv2.putText(frame, ts, (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                            (0, 255, 0), 2)

                ok, jpeg = cv2.imencode(".jpg", frame,
                                        [cv2.IMWRITE_JPEG_QUALITY, 70])
                if not ok:
                    continue
                b64 = base64.b64encode(jpeg.tobytes()).decode("ascii")

                # Critical section: write to buffer under mutex
                GLOBAL_MUTEX.acquire()
                try:
                    self.buffer.produce({
                        "ts": time.time(),
                        "b64": b64,
                        "bytes": jpeg.tobytes(),
                    })
                finally:
                    GLOBAL_MUTEX.release()

                self.frames_produced += 1
                now = time.time()
                self._fps_times.append(now)
                if len(self._fps_times) >= 2:
                    span = self._fps_times[-1] - self._fps_times[0]
                    self.last_fps = (len(self._fps_times) - 1) / span if span > 0 else 0.0

                GLOBAL_SCHEDULER.tick_cpu(self.NAME, 0.001)
                time.sleep(self._artificial_delay_ms / 1000.0)
            except Exception:
                time.sleep(0.1)

        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
        GLOBAL_SCHEDULER.set_state(self.NAME, ThreadState.BLOCKED)
