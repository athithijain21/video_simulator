import React from "react";

export default function WebcamPanel({ frame, fps, connected }) {
  return (
    <div className="panel relative">
      <div className="flex items-center justify-between mb-3">
        <h2 className="h-title m-0">Original Feed</h2>
        <div className="flex items-center gap-2">
          <span
            className={`w-2 h-2 rounded-full ${connected ? "bg-green-400 animate-pulseDot" : "bg-red-500"}`}
          />
          <span className="text-xs text-slate-400">
            {connected ? "Connected" : "Disconnected"}
          </span>
        </div>
      </div>
      <div className="relative bg-black rounded-lg overflow-hidden aspect-video flex items-center justify-center">
        {frame ? (
          <img
            src={`data:image/jpeg;base64,${frame}`}
            alt="webcam"
            className="w-full h-full object-contain"
          />
        ) : (
          <span className="text-slate-500">Waiting for frames…</span>
        )}
        <div className="absolute top-2 right-2 bg-black/60 px-2 py-1 rounded text-xs font-mono text-green-400">
          {fps?.toFixed?.(1) || "0.0"} FPS
        </div>
      </div>
    </div>
  );
}
