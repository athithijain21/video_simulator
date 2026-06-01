import cv2
import threading
import time
from master_clock import master_clock

SYNC_THRESHOLD = 0.040  # 40ms tolerance

class DisplayConsumer(threading.Thread):
    def __init__(self, video_buffer, audio_buffer):
        super().__init__(daemon=True)
        self.video_buffer = video_buffer
        self.audio_buffer = audio_buffer
        self.running = False
        self.frames_displayed = 0
        self.frames_dropped = 0

    def run(self):
        self.running = True
        while self.running:
            v_item = self.video_buffer.read(timeout=0.033)
            if v_item is None:
                continue

            v_ts, frame = v_item
            av_diff = master_clock.get_av_diff()

            if av_diff > SYNC_THRESHOLD:
                # Video too far ahead — wait for audio to catch up
                time.sleep(av_diff - SYNC_THRESHOLD)

            elif av_diff < -SYNC_THRESHOLD:
                # Audio ahead — drop this video frame to catch up
                self.frames_dropped += 1
                continue

            # Display the frame
            cv2.imshow("Synchronized Output", frame)
            self.frames_displayed += 1

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    def stop(self):
        self.running = False
        cv2.destroyAllWindows()