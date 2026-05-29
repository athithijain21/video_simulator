import React from "react";

function Padlock({ locked }) {
  const color = locked ? "#ef4444" : "#22c55e";
  return (
    <svg width="48" height="48" viewBox="0 0 24 24" fill="none">
      <rect x="4" y="11" width="16" height="10" rx="2" fill={color} />
      <path d="M8 11V8a4 4 0 018 0v3" stroke={color} strokeWidth="2" fill="none" />
    </svg>
  );
}

function Log({ entries }) {
  return (
    <div className="text-[10px] font-mono mt-2 space-y-0.5 max-h-16 overflow-y-auto">
      {(entries || []).map((e, i) => (
        <div key={i} className="text-slate-400">
          {new Date(e.timestamp * 1000).toLocaleTimeString()} {e.operation} → {String(e.value)}{" "}
          <span className="text-slate-500">[{e.thread}]</span>
        </div>
      ))}
    </div>
  );
}

export default function SyncViz({ sync }) {
  const m = sync?.mutex || {};
  const b = sync?.binary_semaphore || {};
  const c = sync?.counting_semaphore || {};

  const cMax = c.max || 30;
  const cVal = c.value ?? 0;

  return (
    <div className="panel">
      <h2 className="h-title">Synchronization Primitives</h2>
      <div className="grid grid-cols-3 gap-3">
        <div>
          <div className="text-xs text-slate-400 mb-1">Mutex Lock</div>
          <div className="flex items-center gap-2">
            <Padlock locked={m.locked} />
            <div className="text-xs">
              <div className={m.locked ? "text-red-300" : "text-green-300"}>
                {m.locked ? "LOCKED" : "UNLOCKED"}
              </div>
              <div className="text-slate-400">Owner: {m.owner || "—"}</div>
              <div className="text-slate-400">Acq: {m.acquisitions || 0}</div>
            </div>
          </div>
          <Log entries={m.log} />
        </div>

        <div>
          <div className="text-xs text-slate-400 mb-1">Binary Semaphore</div>
          <div className="flex items-center gap-3">
            <div className={`w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg ${b.value === 1 ? "bg-green-500/30 text-green-200" : "bg-red-500/30 text-red-200"}`}>
              {b.value ?? 0}
            </div>
            <div className="text-xs text-slate-400">{b.name}</div>
          </div>
          <Log entries={b.log} />
        </div>

        <div>
          <div className="text-xs text-slate-400 mb-1">Counting Semaphore</div>
          <div className="text-2xl font-bold">{cVal} <span className="text-xs text-slate-400">/ {cMax}</span></div>
          <div className="grid grid-cols-10 gap-0.5 mt-1">
            {Array.from({ length: cMax }).map((_, i) => (
              <div key={i} className={`h-2 rounded-sm ${i < cVal ? "bg-teal-400" : "bg-slate-700"}`} />
            ))}
          </div>
          <Log entries={c.log} />
        </div>
      </div>
    </div>
  );
}
