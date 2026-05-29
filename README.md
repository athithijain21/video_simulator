# Smart Multimedia Playback Simulator

A real-time, web-based simulator that demonstrates core **Operating System**
concepts — process/thread management, synchronization, and CPU scheduling —
by visualizing a live webcam feed flowing through a classical
**producer / bounded-buffer / consumer** pipeline.

Built as a 4th-semester OS Problem-Based Learning (PBL) project.

---

## 1. OS Concepts Demonstrated

| OS Concept | Where it lives | What you see |
|---|---|---|
| Producer / Consumer pattern | `webcam.py`, `display_consumer.py`, `ring_buffer.py` | Webcam frames flow into a 30-slot circular buffer; display thread drains them |
| Bounded Buffer | `ring_buffer.py` | Live circular slot diagram, dropped-frame counter |
| Mutex (mutual exclusion) | `sync_primitives.py` | Animated padlock + operation log |
| Binary & Counting Semaphores | `sync_primitives.py` | Live value + recent wait/signal log |
| Priority CPU Scheduling | `scheduler.py` | HIGH / MEDIUM / LOW priority lanes |
| Round-robin within a priority | `scheduler.py` | Longest-waiting thread served first |
| Aging (anti-starvation) | `scheduler.py` | LOW threads waiting >5s get a `PROMOTED` badge |
| Background workload | `load_generator.py` | "+ Add 10 Threads" spawns CPU-busy workers |
| Race condition | `scenarios.py` | Toggle disables mutex → visible buffer corruption |
| Performance monitoring | `performance_monitor.py` | CPU / RAM / FPS / buffer charts |

---

## 2. Architecture

```
                    ┌──────────────────────────────────────┐
                    │            React Frontend            │
                    │  (Vite + Tailwind + Chart.js)        │
                    └───────────────┬──────────────────────┘
                                    │ HTTP (polling 100–500 ms)
                                    ▼
                    ┌──────────────────────────────────────┐
                    │           FastAPI (main.py)          │
                    └───────────────┬──────────────────────┘
                                    │
   ┌────────────────┐   produce()   │   consume()   ┌────────────────┐
   │ ProducerThread │──────────────▶│◀──────────────│ ConsumerThread │
   │  (HIGH, cv2)   │   [mutex]     │   [mutex]     │   (MEDIUM)     │
   └────────────────┘               ▼               └────────────────┘
                              ┌───────────┐
                              │RingBuffer │ ← Mutex, BinarySem, CountSem
                              │ (30 slots)│
                              └───────────┘
                                    ▲
                              ┌───────────┐
                              │ Scheduler │ ← aging, round-robin
                              └───────────┘
                                    ▲
                              ┌────────────┐
                              │ LOW workers│  (DummyLoadGenerator)
                              └────────────┘
```

---

## 3. Prerequisites

- Python **3.10+**
- Node.js **18+**
- A webcam (optional — a synthetic animated feed is shown if none is found)
- Linux / macOS / Windows

---

## 4. Installation

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend
```bash
cd frontend
npm install
```

---

## 5. Running

Open two terminals.

**Terminal 1 — Backend (port 8000)**
```bash
cd backend
PORT=8000 python main.py
# or:  uvicorn main:app --host 0.0.0.0 --port 8000
```

**Terminal 2 — Frontend (port 5173)**
```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>.

Environment variables:
- Backend: `PORT` (default `8000`)
- Frontend: `VITE_API_BASE` (default `http://localhost:8000`)

---

## 6. Scenario Walkthrough

1. **Normal Operation** — Producer runs at ~30 fps; buffer hovers around
   40–60 % occupancy; consumer keeps up; FPS is steady.
2. **Buffer Underrun** — Producer delay is set to 600 ms. The buffer
   drains, the consumer thread spends most of its time `WAITING`, and the
   FPS chart visibly drops.
3. **Race Condition Demo** — The mutex is disabled. Concurrent
   read/write may serve a stale or partial frame; the buffer state UI
   shows `Mutex: DISABLED` in red. Switch back to *Normal* to restore.
4. **Thread Starvation** — 80 LOW priority threads are spawned. The CPU
   chart spikes, the consumer's `wait_time` grows, and after ~5 s, any
   starved LOW thread gets a `PROMOTED` badge (aging).
5. **Priority Scheduling** — The HIGH producer priority is re-enforced
   and producer delay is reset, ensuring the webcam stream remains
   smooth even under load.

---

## 7. API Quick Reference

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/frame` | Latest frame (base64 JSON) |
| GET | `/frame.mjpeg` | MJPEG stream |
| GET | `/metrics` | Performance metrics |
| GET | `/buffer/state` | Ring-buffer state |
| GET | `/scheduler/state` | Scheduler queues |
| GET | `/sync/state` | Mutex + semaphores |
| GET | `/threads` | All registered threads |
| POST | `/control/webcam` | `{action: start\|stop\|pause\|resume}` |
| POST | `/control/load` | `{action: enable\|disable\|add10\|remove}` |
| POST | `/control/delay` | `{ms: int}` |
| POST | `/scenario` | `{name: normal\|underrun\|race\|starvation\|priority}` |

Full details: see [`API_DOCS.md`](./API_DOCS.md).

---

## 8. Folder Structure

```
smart-multimedia-os/
├── backend/
│   ├── main.py
│   ├── webcam.py
│   ├── ring_buffer.py
│   ├── sync_primitives.py
│   ├── scheduler.py
│   ├── load_generator.py
│   ├── performance_monitor.py
│   ├── display_consumer.py
│   ├── scenarios.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/...
│   │   └── hooks/useMetrics.js
│   ├── package.json
│   └── tailwind.config.js
├── README.md
└── API_DOCS.md
```

---

## 9. Testing Procedures

### 9.1 Unit test — RingBuffer
```python
from ring_buffer import RingBuffer
import threading

rb = RingBuffer(3)
assert rb.is_empty()
rb.produce("a"); rb.produce("b"); rb.produce("c")
assert rb.is_full()
rb.produce("d")        # overflow → drops "a"
assert rb.dropped_frames == 1
assert rb.consume() == "b"

# Thread safety
def worker():
    for i in range(1000): rb.produce(i)
ts = [threading.Thread(target=worker) for _ in range(4)]
[t.start() for t in ts]; [t.join() for t in ts]
print("OK, dropped:", rb.dropped_frames)
```

### 9.2 Integration test — Pipeline
1. Start backend, wait 5 s.
2. `curl http://localhost:8000/metrics` — verify `frames_produced > 0`
   and `frames_consumed > 0`.

### 9.3 Load test
```bash
for i in 1 2 3 4 5; do
  curl -X POST -H "Content-Type: application/json" \
    -d '{"action":"add10"}' http://localhost:8000/control/load
done
curl http://localhost:8000/scheduler/state | jq '.queues.LOW | length'
# expect 50; no deadlock
```

### 9.4 Scenario test
For each of `normal / underrun / race / starvation / priority`:
```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"name":"underrun"}' http://localhost:8000/scenario
sleep 3
curl http://localhost:8000/metrics
```
Expected: buffer occupancy drops, FPS decreases. Restore with `normal`.

### 9.5 API test (curl)
```bash
curl http://localhost:8000/health
curl http://localhost:8000/metrics
curl http://localhost:8000/buffer/state
curl http://localhost:8000/scheduler/state
curl http://localhost:8000/sync/state
curl -X POST -H "Content-Type: application/json" -d '{"ms":200}' \
  http://localhost:8000/control/delay
```

---

## 10. Known Limitations & Future Improvements

- The scheduler is **simulated** (informational only) — it does not preempt
  real OS threads; aging promotes priority labels and the producer's
  artificial delay is the lever used to demonstrate scheduling effects.
- Webcam access on remote/headless machines requires `cv2.VideoCapture` to
  succeed; otherwise a synthetic animated feed is shown.
- Race-condition demonstration produces only mild visual glitches because
  Python's GIL serializes most operations. A C-extension worker would
  produce stronger corruption.
- No persistence — all metrics are in memory.
- Future: add WebSocket streaming, MLFQ scheduling, deadlock demo,
  multi-camera support, recorded session replay.
