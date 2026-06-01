import cv2
import time
import threading
from master_clock import master_clock

class WebcamProducer(threading.Thread):
    def __init__(self, video_buffer, target_fps=30):
        super().__init__(daemon=True)
        self.video_buffer = video_buffer
        self.target_fps = target_fps
        self.frame_interval = 1.0 / target_fps
        self.running = False
        self.frames_produced = 0

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FPS, self.target_fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # KEY: prevents stale frames

        self.running = True
        while self.running:
            t0 = time.perf_counter()

            ret, frame = cap.read()   # Heavy work OUTSIDE lock
            if ret:
                ts = master_clock.now()
                master_clock.update_video_pts(ts)
                self.video_buffer.write((ts, frame))  # Only lock inside write()
                self.frames_produced += 1

            # Rate limiting — prevents CPU spike
            elapsed = time.perf_counter() - t0
            sleep = self.frame_interval - elapsed
            if sleep > 0:
                time.sleep(sleep)

        cap.release()

    def stop(self):
        self.running = False