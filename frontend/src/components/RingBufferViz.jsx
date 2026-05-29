import React from "react";

export default function RingBufferViz({ buffer }) {
  const cap = buffer?.capacity || 30;
  const slots = buffer?.slots || Array(cap).fill("empty");
  const head = buffer?.head ?? 0;
  const tail = buffer?.tail ?? 0;
  const occ = buffer?.occupancy_percent || 0;
  const dropped = buffer?.dropped_frames || 0;

  const R = 90;
  const cx = 110, cy = 110;
  return (
    <div className="panel">
      <div className="flex items-center justify-between mb-3">
        <h2 className="h-title m-0">Ring Buffer</h2>
        <span className="pill bg-red-500/20 text-red-300">Dropped: {dropped}</span>
      </div>
      <div className="flex gap-4 items-center">
        <svg width="220" height="220" viewBox="0 0 220 220">
          {slots.map((s, i) => {
            const a = (i / cap) * Math.PI * 2 - Math.PI / 2;
            const x = cx + Math.cos(a) * R;
            const y = cy + Math.sin(a) * R;
            const fill = s === "occupied" ? "#14b8a6" : "transparent";
            const stroke = s === "occupied" ? "#0f766e" : "#475569";
            return (
              <circle key={i} cx={x} cy={y} r={8} fill={fill} stroke={stroke} strokeWidth={1.5} />
            );
          })}
          {/* head pointer */}
          {(() => {
            const a = (head / cap) * Math.PI * 2 - Math.PI / 2;
            const x = cx + Math.cos(a) * (R - 22);
            const y = cy + Math.sin(a) * (R - 22);
            return <text x={x} y={y} fontSize="10" fill="#f59e0b" textAnchor="middle">H</text>;
          })()}
          {(() => {
            const a = (tail / cap) * Math.PI * 2 - Math.PI / 2;
            const x = cx + Math.cos(a) * (R - 38);
            const y = cy + Math.sin(a) * (R - 38);
            return <text x={x} y={y} fontSize="10" fill="#38bdf8" textAnchor="middle">T</text>;
          })()}
          <text x={cx} y={cy - 4} fontSize="12" fill="#94a3b8" textAnchor="middle">Buffer</text>
          <text x={cx} y={cy + 14} fontSize="18" fill="#e2e8f0" textAnchor="middle" fontWeight="bold">
            {buffer?.count ?? 0}/{cap}
          </text>
        </svg>
        <div className="flex-1">
          <div className="text-xs text-slate-400 mb-1">Occupancy</div>
          <div className="w-full h-3 bg-slate-700 rounded overflow-hidden">
            <div className="h-full bg-teal-400 transition-all" style={{ width: `${occ}%` }} />
          </div>
          <div className="text-xs text-slate-300 mt-1">{occ}%</div>
          <div className="mt-3 text-xs text-slate-400">
            <div>Head (Producer write): <span className="text-amber-300">{head}</span></div>
            <div>Tail (Consumer read): <span className="text-sky-300">{tail}</span></div>
            <div>Mutex: {buffer?.mutex_enabled ? <span className="text-green-300">ENABLED</span> : <span className="text-red-300">DISABLED</span>}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
