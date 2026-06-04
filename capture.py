import cv2
import win32pipe, win32file
import time

# Create the specific OS named pipe matching the C++ file
pipe_name = r'\\.\pipe\WebcamPipe'
print(r"[*] Creating Windows Named Pipe: \\.\pipe\WebcamPipe")

pipe = win32pipe.CreateNamedPipe(
    pipe_name,
    win32pipe.PIPE_ACCESS_OUTBOUND,
    win32pipe.PIPE_TYPE_BYTE | win32pipe.PIPE_READMODE_BYTE | win32pipe.PIPE_WAIT,
    1, 65536, 65536, 0, None
)

# Open local hardware webcam (Index 0)
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) # DirectShow backend for stability
if not cap.isOpened():
    print("[-] Error: Hardware webcam could not be initialized.")
    exit()

print("[*] Waiting for C++ Scheduler Dashboard to connect...")
win32pipe.ConnectNamedPipe(pipe, None)
print("[+] C++ Scheduler Connected! Streaming raw video workload...")

try:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Downscale the resolution to optimize pipe transfers for the demo
        small_frame = cv2.resize(frame, (160, 120))
        
        # Display the actual live camera capture stream window
        cv2.imshow("Hardware Webcam Feed (Workload Source)", small_frame)
        
        # Flatten matrix into sequential raw bytes
        raw_bytes = small_frame.tobytes()
        
        try:
            # Write bytes directly to the C++ process through kernel memory
            win32file.WriteFile(pipe, raw_bytes)
        except win32file.error as e:
            print(f"\n[-] Pipe broken or closed by client. Exiting. Details: {e}")
            break
            
        # Standard windows frame tick (30 FPS throttle)
        if cv2.waitKey(30) & 0xFF == 27:
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    win32file.CloseHandle(pipe)