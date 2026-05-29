import React, { useState } from "react";

const SCENARIOS = [
  { id: "normal", label: "Normal Operation", color: "bg-blue-600 hover:bg-blue-500" },
  { id: "underrun", label: "Buffer Underrun", color: "bg-orange-600 hover:bg-orange-500" },
  { id: "race", label: "Race Condition", color: "bg-red-600 hover:bg-red-500" },
  { id: "starvation", label: "Thread Starvation", color: "bg-purple-600 hover:bg-purple-500" },
  { id: "priority", label: "Priority Scheduling", color: "bg-green-600 hover:bg-green-500" },
];

export default function ScenarioControls({ api, scheduler }) {
  const [active, setActive] = useState({ active: "normal", description: "Default state" });
  const lowCount = (scheduler?.queues?.LOW || []).length;

  const run = async (id) => {
    const r = await api.scenario(id);
    setActive(r.data);
  };

  return (
    <div className="panel">
      <h2 className="h-title">Demonstration Scenarios</h2>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
        {SCENARIOS.map((s) => (
          <button key={s.id}
            onClick={() => run(s.id)}
            className={`text-xs font-semibold py-2 px-2 rounded ${s.color} text-white transition`}>
            {s.label}
          </button>
        ))}
      </div>

      <div className={`mt-3 p-3 rounded-lg border text-sm
        ${active.active === "normal" ? "bg-blue-500/10 border-blue-500/40" :
          active.active === "underrun" ? "bg-orange-500/10 border-orange-500/40" :
          active.active === "race" ? "bg-red-500/10 border-red-500/40" :
          active.active === "starvation" ? "bg-purple-500/10 border-purple-500/40" :
          "bg-green-500/10 border-green-500/40"}`}>
        <div className="font-semibold uppercase text-xs tracking-wider">Active: {active.active}</div>
        <div className="text-slate-300 text-xs mt-1">{active.description}</div>
      </div>

      <div className="mt-3 grid grid-cols-3 gap-2">
        <button onClick={() => api.load("add10")}
          className="text-xs py-2 bg-slate-700 hover:bg-slate-600 rounded">+ Add 10 Threads</button>
        <button onClick={() => api.load("disable")}
          className="text-xs py-2 bg-slate-700 hover:bg-slate-600 rounded">Remove All Load</button>
        <div className="text-xs py-2 px-2 bg-black/30 rounded text-center">
          Load threads: <span className="font-bold text-amber-300">{lowCount}</span>
        </div>
      </div>

      <div className="mt-2 grid grid-cols-3 gap-2">
        <button onClick={() => api.webcam("resume")}
          className="text-xs py-2 bg-emerald-700 hover:bg-emerald-600 rounded">Start</button>
        <button onClick={() => api.webcam("pause")}
          className="text-xs py-2 bg-yellow-700 hover:bg-yellow-600 rounded">Pause</button>
        <button onClick={() => api.webcam("stop")}
          className="text-xs py-2 bg-rose-700 hover:bg-rose-600 rounded">Stop</button>
      </div>
    </div>
  );
}
