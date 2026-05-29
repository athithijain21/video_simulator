"""
main.py
=======
FastAPI entrypoint for the Smart Multimedia Playback Simulator.

OS Concepts Demonstrated:
- Producer-Consumer with bounded buffer
- Mutex / Binary / Counting semaphores
- Priority scheduling with aging
- Background workload / thread starvation
- Performance monitoring
"""

from __future__ import annotations

import os
import signal
import sys
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from display_consumer import ConsumerThread
from load_generator import DummyLoadGenerator
from performance_monitor import PerformanceMonitor
from ring_buffer import RingBuffer
from scenarios import ScenarioController
from scheduler import GLOBAL_SCHEDULER
from sync_primitives import get_all_state
from webcam import ProducerThread

PORT = int(os.environ.get("PORT", "8000"))

# Shared singletons
BUFFER = RingBuffer(capacity=30)
PRODUCER = ProducerThread(BUFFER)
CONSUMER = ConsumerThread(BUFFER)
LOAD_GEN = DummyLoadGenerator()
MONITOR = PerformanceMonitor(BUFFER, PRODUCER, CONSUMER)
SCENARIOS = ScenarioController(BUFFER, PRODUCER, LOAD_GEN)


@asynccontextmanager
async def lifespan(app: FastAPI):
    PRODUCER.start()
    CONSUMER.start()
    MONITOR.start()

    def _shutdown(signum, frame):
        PRODUCER.stop()
        CONSUMER.stop()
        MONITOR.stop()
        LOAD_GEN.stop_all()
        GLOBAL_SCHEDULER.shutdown()
        sys.exit(0)

    try:
        signal.signal(signal.SIGINT, _shutdown)
        signal.signal(signal.SIGTERM, _shutdown)
    except ValueError:
        pass  # Not main thread on some platforms

    yield

    PRODUCER.stop()
    CONSUMER.stop()
    MONITOR.stop()
    LOAD_GEN.stop_all()
    GLOBAL_SCHEDULER.shutdown()


app = FastAPI(title="Smart Multimedia Playback Simulator", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------- Models -------------- #
class WebcamControl(BaseModel):
    action: str  # start | stop | pause | resume


class LoadControl(BaseModel):
    action: str  # enable | disable | add10 | remove


class DelayControl(BaseModel):
    ms: int


class ScenarioRequest(BaseModel):
    name: str


# -------------- Routes -------------- #
@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/frame")
def frame():
    """Return the latest frame as base64 JSON."""
    f = CONSUMER.get_current_frame()
    if not f:
        # fallback to peek latest from buffer
        f = BUFFER.peek_latest()
    if not f:
        return JSONResponse({"frame": None, "ts": None})
    return JSONResponse({"frame": f.get("b64"), "ts": f.get("ts")})


@app.get("/frame.mjpeg")
def frame_mjpeg():
    """MJPEG streaming endpoint (optional)."""

    def gen():
        import time as _t
        while True:
            f = CONSUMER.get_current_frame() or BUFFER.peek_latest()
            if f and f.get("bytes"):
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                       + f["bytes"] + b"\r\n")
            _t.sleep(0.05)

    return StreamingResponse(gen(),
                             media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/metrics")
def metrics() -> Dict[str, Any]:
    return MONITOR.get_metrics()


@app.get("/buffer/state")
def buffer_state() -> Dict[str, Any]:
    return BUFFER.get_state()


@app.get("/scheduler/state")
def scheduler_state() -> Dict[str, Any]:
    return {
        "queues": GLOBAL_SCHEDULER.get_queue_snapshot(),
        "total": GLOBAL_SCHEDULER.get_active_count(),
    }


@app.get("/sync/state")
def sync_state() -> Dict[str, Any]:
    return get_all_state()


@app.get("/threads")
def threads() -> Dict[str, Any]:
    return {"threads": GLOBAL_SCHEDULER.get_all_threads()}


@app.post("/control/webcam")
def control_webcam(req: WebcamControl) -> Dict[str, Any]:
    action = req.action.lower()
    if action == "start":
        if not PRODUCER.is_alive():
            # restart by creating a fresh thread is non-trivial; resume instead
            PRODUCER.resume()
        else:
            PRODUCER.resume()
    elif action == "stop":
        PRODUCER.pause()
    elif action == "pause":
        PRODUCER.pause()
    elif action == "resume":
        PRODUCER.resume()
    else:
        raise HTTPException(400, "invalid action")
    return {"ok": True, "action": action}


@app.post("/control/load")
def control_load(req: LoadControl) -> Dict[str, Any]:
    action = req.action.lower()
    if action == "enable" or action == "add10":
        count = LOAD_GEN.add_threads(10)
    elif action == "disable" or action == "remove":
        LOAD_GEN.stop_all()
        count = 0
    else:
        raise HTTPException(400, "invalid action")
    return {"ok": True, "count": count}


@app.post("/control/delay")
def control_delay(req: DelayControl) -> Dict[str, Any]:
    PRODUCER.set_artificial_delay(req.ms)
    return {"ok": True, "delay_ms": req.ms}


@app.post("/scenario")
def scenario(req: ScenarioRequest) -> Dict[str, Any]:
    return SCENARIOS.run(req.name)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False)
