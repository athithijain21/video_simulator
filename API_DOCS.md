# API Documentation

Base URL: `http://localhost:8000`
All responses are JSON unless stated otherwise. CORS is enabled for
`http://localhost:5173`.

---

## GET `/health`
Liveness probe.

**Response 200**
```json
{ "status": "ok" }
```

---

## GET `/frame`
Latest webcam frame (base64-encoded JPEG).

**Response 200**
```json
{ "frame": "<base64 string or null>", "ts": 1714671100.234 }
```

---

## GET `/frame.mjpeg`
**Content-Type:** `multipart/x-mixed-replace; boundary=frame` — MJPEG stream
suitable for `<img src="…/frame.mjpeg">`.

---

## GET `/metrics`
Live performance metrics.

**Response 200**
```json
{
  "cpu_percent": 23.4,
  "ram_percent": 54.1,
  "fps": 29.8,
  "buffer_occupancy_percent": 46.7,
  "dropped_frames": 12,
  "active_thread_count": 7,
  "frames_produced": 1893,
  "frames_consumed": 1872,
  "timestamp": 1714671100.456
}
```

| Field | Type | Description |
|---|---|---|
| `cpu_percent` | number | System CPU % (psutil) |
| `ram_percent` | number | System RAM % (psutil) |
| `fps` | number | Producer FPS (1s rolling) |
| `buffer_occupancy_percent` | number | Ring buffer fill % |
| `dropped_frames` | int | Frames dropped due to overflow |
| `active_thread_count` | int | Threads registered with scheduler |
| `frames_produced` | int | Lifetime producer count |
| `frames_consumed` | int | Lifetime consumer count |
| `timestamp` | number | Unix time of sample |

---

## GET `/buffer/state`
Ring-buffer snapshot.

**Response 200**
```json
{
  "capacity": 30,
  "count": 14,
  "head": 19,
  "tail": 5,
  "occupancy_percent": 46.67,
  "dropped_frames": 12,
  "slots": ["empty","occupied","occupied", "..."],
  "mutex_enabled": true
}
```

`slots[i]` ∈ `{"occupied","empty"}`.

---

## GET `/scheduler/state`
Priority queues.

**Response 200**
```json
{
  "queues": {
    "HIGH":   [{ "name": "ProducerThread-Webcam", "priority": 0, "priority_label": "HIGH",
                 "original_priority": "HIGH", "state": "running",
                 "cpu_time": 3.21, "wait_time": 0.04, "context_switches": 17,
                 "promoted": false, "current_wait": 0 }],
    "MEDIUM": [],
    "LOW":    []
  },
  "total": 3
}
```

`state` ∈ `{"running","waiting","blocked"}`.

---

## GET `/sync/state`
Mutex + semaphores.

**Response 200**
```json
{
  "mutex": {
    "name": "buffer_mutex", "locked": false, "owner": null,
    "acquisitions": 1893,
    "log": [{ "timestamp": 1714671100.1, "operation": "release",
              "thread": "ProducerThread-Webcam", "value": "unlocked" }]
  },
  "binary_semaphore": { "name": "frame_ready", "value": 1, "log": [] },
  "counting_semaphore": { "name": "empty_slots", "value": 16, "max": 30, "log": [] }
}
```

---

## GET `/threads`
All registered threads.

**Response 200**
```json
{ "threads": [ { "name": "...", "priority": 0, "priority_label": "HIGH",
                 "original_priority": "HIGH", "state": "running",
                 "cpu_time": 3.21, "wait_time": 0.04,
                 "context_switches": 17, "promoted": false } ] }
```

---

## POST `/control/webcam`
Control the producer thread.

**Body**
```json
{ "action": "start" }
```
`action` ∈ `{"start","stop","pause","resume"}`.

**Response 200**: `{ "ok": true, "action": "start" }`
**Response 400**: `{ "detail": "invalid action" }`

---

## POST `/control/load`
Control background CPU load.

**Body**
```json
{ "action": "add10" }
```
`action` ∈ `{"enable","disable","add10","remove"}` (`enable` and `add10`
both add 10 threads; `disable` and `remove` stop all).

**Response 200**: `{ "ok": true, "count": 20 }`

---

## POST `/control/delay`
Set producer artificial delay (ms).

**Body**
```json
{ "ms": 600 }
```

**Response 200**: `{ "ok": true, "delay_ms": 600 }`

---

## POST `/scenario`
Activate a demonstration scenario.

**Body**
```json
{ "name": "underrun" }
```
`name` ∈ `{"normal","underrun","race","starvation","priority"}`.

**Response 200**
```json
{ "active": "underrun",
  "description": "Producer delayed to 600ms — buffer drains, consumer waits." }
```

---

## Error format
FastAPI default:
```json
{ "detail": "<message>" }
```
HTTP `4xx` for bad input, `5xx` for unexpected server errors.
