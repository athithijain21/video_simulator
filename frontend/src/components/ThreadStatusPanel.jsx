import React from "react";

const PRIO_COLORS = {
  HIGH: "bg-red-500/20 text-red-300 border-red-500/40",
  MEDIUM: "bg-yellow-500/20 text-yellow-300 border-yellow-500/40",
  LOW: "bg-slate-500/20 text-slate-300 border-slate-500/40",
};
const STATE_COLORS = {
  running: "bg-green-500/20 text-green-300",
  waiting: "bg-yellow-500/20 text-yellow-300",
  blocked: "bg-red-500/20 text-red-300",
};

function Card({ name, priority, state, frames, wait }) {
  return (
    <div className="flex-1 panel">
      <div className="flex items-center justify-between">
        <div className="font-semibold text-sm">{name}</div>
        <span className={`pill border ${PRIO_COLORS[priority] || PRIO_COLORS.LOW}`}>{priority}</span>
      </div>
      <div className="mt-3 flex items-center gap-2">
        <span className={`pill ${STATE_COLORS[state] || STATE_COLORS.waiting}`}>
          {state === "running" && (
            <span className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulseDot" />
          )}
          {state?.toUpperCase()}
        </span>
      </div>
      <div className="mt-3 text-xs text-slate-400 space-y-1">
        <div>Frames: <span className="text-slate-200">{frames ?? "–"}</span></div>
        <div>Wait time: <span className="text-slate-200">{wait?.toFixed?.(2) ?? "0.00"}s</span></div>
      </div>
    </div>
  );
}

export default function ThreadStatusPanel({ scheduler, metrics }) {
  const find = (label, namePart) => {
    const q = scheduler?.queues || {};
    const all = [...(q.HIGH || []), ...(q.MEDIUM || []), ...(q.LOW || [])];
    return all.find((t) => t.name.includes(namePart));
  };
  const producer = find("Producer", "Producer");
  const consumer = find("Consumer", "Consumer");
  const lowCount = (scheduler?.queues?.LOW || []).length;

  return (
    <div className="flex gap-4">
      <Card
        name="Producer (Webcam)"
        priority="HIGH"
        state={producer?.state || "waiting"}
        frames={metrics?.frames_produced}
        wait={producer?.current_wait}
      />
      <Card
        name="Consumer (Display)"
        priority="MEDIUM"
        state={consumer?.state || "waiting"}
        frames={metrics?.frames_consumed}
        wait={consumer?.current_wait}
      />
      <Card
        name={`Load Threads (${lowCount})`}
        priority="LOW"
        state={lowCount > 0 ? "running" : "waiting"}
        frames={"–"}
        wait={0}
      />
    </div>
  );
}
