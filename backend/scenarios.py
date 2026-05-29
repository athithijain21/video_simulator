"""
scenarios.py
============
OS Concept Demonstrated: Scenario Orchestration

ScenarioController toggles internal parameters of the running system to
illustrate specific OS behaviors: normal operation, buffer underrun,
race condition, thread starvation, and priority scheduling.
"""

from __future__ import annotations

from typing import Any, Dict

from load_generator import DummyLoadGenerator
from ring_buffer import RingBuffer
from scheduler import GLOBAL_SCHEDULER, Priority
from webcam import ProducerThread


class ScenarioController:
    def __init__(self, buffer: RingBuffer, producer: ProducerThread,
                 load_gen: DummyLoadGenerator) -> None:
        self.buffer = buffer
        self.producer = producer
        self.load_gen = load_gen
        self.active: str = "normal"

    def normal_operation(self) -> Dict[str, Any]:
        self.buffer.set_mutex_enabled(True)
        self.producer.set_artificial_delay(33)
        self.load_gen.stop_all()
        GLOBAL_SCHEDULER.reset_priority(self.producer.NAME)
        self.active = "normal"
        return {"active": "normal",
                "description": "Producer ~30fps, mutex enabled, no extra load."}

    def buffer_underrun(self) -> Dict[str, Any]:
        self.producer.set_artificial_delay(600)
        self.active = "underrun"
        return {"active": "underrun",
                "description": "Producer delayed to 600ms — buffer drains, consumer waits."}

    def race_condition_demo(self) -> Dict[str, Any]:
        self.buffer.set_mutex_enabled(False)
        self.active = "race"
        return {"active": "race",
                "description": "Mutex DISABLED — concurrent reads/writes may corrupt data."}

    def thread_starvation(self) -> Dict[str, Any]:
        existing = self.load_gen.get_count()
        to_add = max(0, 80 - existing)
        self.load_gen.add_threads(to_add)
        self.active = "starvation"
        return {"active": "starvation",
                "description": "80 LOW-priority threads spawned — observe consumer wait time."}

    def priority_scheduling(self) -> Dict[str, Any]:
        GLOBAL_SCHEDULER.set_priority(self.producer.NAME, Priority.HIGH)
        self.producer.set_artificial_delay(33)
        self.active = "priority"
        return {"active": "priority",
                "description": "HIGH-priority producer preserved — webcam FPS stays smooth."}

    def run(self, name: str) -> Dict[str, Any]:
        mapping = {
            "normal": self.normal_operation,
            "underrun": self.buffer_underrun,
            "race": self.race_condition_demo,
            "starvation": self.thread_starvation,
            "priority": self.priority_scheduling,
        }
        fn = mapping.get(name)
        if not fn:
            return {"active": self.active, "description": "unknown scenario"}
        return fn()
