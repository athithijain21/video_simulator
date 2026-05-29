import React from "react";
import useMetrics from "./hooks/useMetrics";
import WebcamPanel from "./components/WebcamPanel";
import ThreadStatusPanel from "./components/ThreadStatusPanel";
import RingBufferViz from "./components/RingBufferViz";
import SchedulerViz from "./components/SchedulerViz";
import SyncViz from "./components/SyncViz";
import PerformanceDashboard from "./components/PerformanceDashboard";
import ScenarioControls from "./components/ScenarioControls";

export default function App() {
  const { metrics, buffer, scheduler, sync, frame, api } = useMetrics();
  const connected = !!metrics?.timestamp;

  return (
    <div className="min-h-screen p-4 lg:p-6">
      <header className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Smart Multimedia Playback Simulator</h1>
          <p className="text-xs text-slate-400">
            Operating Systems PBL — Producer/Consumer · Synchronization · Priority Scheduling
          </p>
        </div>
        <div className="text-xs text-slate-400">
          Backend: <span className={connected ? "text-green-400" : "text-red-400"}>
            {connected ? "online" : "offline"}
          </span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
        <div className="lg:col-span-3 space-y-4">
          <WebcamPanel frame={frame} fps={metrics?.fps} connected={connected} />
          <ThreadStatusPanel scheduler={scheduler} metrics={metrics} />
          <ScenarioControls api={api} scheduler={scheduler} />
        </div>
        <div className="lg:col-span-2 space-y-4">
          <PerformanceDashboard metrics={metrics} />
          <RingBufferViz buffer={buffer} />
          <SchedulerViz scheduler={scheduler} />
          <SyncViz sync={sync} />
        </div>
      </div>

      <footer className="mt-6 text-[10px] text-slate-500 text-center">
        4th-Sem OS PBL · FastAPI + React · {new Date().getFullYear()}
      </footer>
    </div>
  );
}
