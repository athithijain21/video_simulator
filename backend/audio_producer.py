import pyaudio
import numpy as np
import threading
import time
from master_clock import master_clock

class AudioProducer(threading.Thread):
    def __init__(self, audio_buffer, sample_rate=44100, chunk=1024):
        super().__init__(daemon=True)
        self.audio_buffer = audio_buffer
        self.sample_rate = sample_rate
        self.chunk = chunk          # Small = low latency
        self.running = False

    def run(self):
        pa = pyaudio.PyAudio()
        stream = pa.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk,
        )

        self.running = True
        while self.running:
            # exception_on_overflow=False prevents crash on buffer overflow
            data = stream.read(self.chunk, exception_on_overflow=False)
            ts = master_clock.now()
            master_clock.update_audio_pts(ts)
            chunk_array = np.frombuffer(data, dtype=np.int16)
            self.audio_buffer.write((ts, chunk_array))

        stream.stop_stream()
        stream.close()
        pa.terminate()

    def stop(self):
        self.running = False