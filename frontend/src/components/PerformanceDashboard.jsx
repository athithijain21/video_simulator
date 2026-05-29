import React, { useEffect, useRef, useState } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { Line } from "react-chartjs-2";

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler
);

const MAX_POINTS = 30;

function useSeries(value) {
  const [data, setData] = useState([]);
  useEffect(() => {
    if (value == null) return;
    setData((d) => [...d.slice(-MAX_POINTS + 1), Number(value) || 0]);
  }, [value]);
  return data;
}

function MiniChart({ label, color, data }) {
  const labels = data.map((_, i) => i);
  return (
    <div className="bg-black/20 rounded-lg p-2">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <Line
        data={{
          labels,
          datasets: [{
            data,
            borderColor: color,
            backgroundColor: color + "30",
            fill: true,
            tension: 0.3,
            pointRadius: 0,
            borderWidth: 2,
          }],
        }}
        options={{
          responsive: true,
          plugins: { legend: { display: false }, tooltip: { enabled: false } },
          scales: {
            x: { display: false },
            y: { display: true, ticks: { color: "#64748b", font: { size: 9 } }, grid: { color: "#1e293b" } },
          },
          animation: false,
        }}
      />
    </div>
  );
}

function MetricCard({ label, value, color = "text-slate-100" }) {
  return (
    <div className="bg-black/20 rounded-lg p-3 text-center">
      <div className="text-xs text-slate-400">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
    </div>
  );
}

export default function PerformanceDashboard({ metrics }) {
  const cpu = useSeries(metrics?.cpu_percent);
  const ram = useSeries(metrics?.ram_percent);
  const fps = useSeries(metrics?.fps);
  const buf = useSeries(metrics?.buffer_occupancy_percent);

  return (
    <div className="panel">
      <h2 className="h-title">Performance Dashboard</h2>
      <div className="grid grid-cols-2 gap-2">
        <MiniChart label="CPU %" color="#ef4444" data={cpu} />
        <MiniChart label="RAM %" color="#3b82f6" data={ram} />
        <MiniChart label="FPS" color="#22c55e" data={fps} />
        <MiniChart label="Buffer %" color="#f59e0b" data={buf} />
      </div>
      <div className="grid grid-cols-4 gap-2 mt-3">
        <MetricCard label="Threads" value={metrics?.active_thread_count ?? 0} />
        <MetricCard label="Dropped" value={metrics?.dropped_frames ?? 0} color="text-red-300" />
        <MetricCard label="Buffer" value={`${metrics?.buffer_occupancy_percent ?? 0}%`} color="text-amber-300" />
        <MetricCard label="FPS" value={metrics?.fps?.toFixed?.(1) ?? "0.0"} color="text-green-300" />
      </div>
    </div>
  );
}
