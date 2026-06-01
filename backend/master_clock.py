import time
import threading

class MasterClock:
    def __init__(self):
        self._start = time.perf_counter()
        self._lock = threading.Lock()
        self.audio_pts = 0.0   # Audio presentation timestamp
        self.video_pts = 0.0   # Video presentation timestamp

    def now(self):
        """Monotonic time in seconds since clock start"""
        return time.perf_counter() - self._start

    def update_audio_pts(self, pts: float):
        with self._lock:
            self.audio_pts = pts

    def update_video_pts(self, pts: float):
        with self._lock:
            self.video_pts = pts

    def get_av_diff(self):
        """Positive = video ahead, Negative = audio ahead"""
        with self._lock:
            return self.video_pts - self.audio_pts

# Singleton — import this everywhere
master_clock = MasterClock()