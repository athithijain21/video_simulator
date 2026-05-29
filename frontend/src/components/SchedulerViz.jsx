import React from "react";

const LANE_BORDER = {
  HIGH: "border-red-500/60",
  MEDIUM: "border-yellow-500/60",
  LOW: "border-slate-500/60",
};
const LANE_BG = {
  HIGH: "bg-red-500/10",
  MEDIUM: "bg-yellow-500/10",
  LOW: "bg-slate-500/10",
};

function Lane({ label, items }) {
  return (
    <div className={`border ${LANE_BORDER[label]} ${LANE_BG[label]} rounded-lg p-2`}>
      <div className="flex items-center justify-between mb-2">
        <div className="text-xs font-semibold tracking-wider">{label}</div>
        <div className="text-xs text-slate-400">{items.length} threads</div>
      </div>
      <div className="flex gap-1 flex-wrap max-h-24 overflow-y-auto">
        {items.length === 0 && <span className="text-xs text-slate-500">— empty —</span>}
        {items.map((t) => (
          <span
            key={t.name}
            className={`pill text-[10px] ${t.state === "running" ? "bg-green-500/30 text-green-200 ring-1 ring-green-400" : "bg-slate-700/60 text-slate-200"}`}
            title={`wait ${t.current_wait}s | cpu ${t.cpu_time}s | sw ${t.context_switches}`}
          >
            {t.state === "running" && <span className="font-bold mr-1">CPU</span>}
            {t.name.replace(/Thread-/, "")}
            {t.promoted && <span className="ml-1 text-amber-300">PROMOTED</span>}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function SchedulerViz({ scheduler }) {
  const q = scheduler?.queues || { HIGH: [], MEDIUM: [], LOW: [] };
  return (
    <div className="panel">
      <h2 className="h-title">Priority Scheduler</h2>
      <div className="space-y-2">
        <Lane label="HIGH" items={q.HIGH || []} />
        <Lane label="MEDIUM" items={q.MEDIUM || []} />
        <Lane label="LOW" items={q.LOW || []} />
      </div>
      <div className="text-[10px] text-slate-500 mt-2">
        Aging: LOW threads waiting more than 5s are promoted to MEDIUM (anti-starvation).
      </div>
    </div>
  );
}
