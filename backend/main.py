from ring_buffer import RingBuffer
from webcam import WebcamProducer
from audio_producer import AudioProducer
from display_consumer import DisplayConsumer

def main():
    # Separate buffers for audio and video
    video_buffer = RingBuffer(capacity=30)
    audio_buffer = RingBuffer(capacity=100)  # Audio needs more slots

    # Create threads
    webcam = WebcamProducer(video_buffer, target_fps=30)
    audio = AudioProducer(audio_buffer)
    display = DisplayConsumer(video_buffer, audio_buffer)

    # Start in correct order
    audio.start()    # Start audio first
    webcam.start()   # Then video
    display.start()  # Then consumer

    try:
        display.join()
    except KeyboardInterrupt:
        webcam.stop()
        audio.stop()
        display.stop()

if __name__ == "__main__":
    main()