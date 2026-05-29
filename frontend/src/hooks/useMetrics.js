import { useEffect, useRef, useState } from "react";
import axios from "axios";

const API = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function usePoll(path, interval, initial = null) {
  const [data, setData] = useState(initial);
  const stopped = useRef(false);
  useEffect(() => {
    stopped.current = false;
    let timer;
    const tick = async () => {
      if (stopped.current) return;
      try {
        const res = await axios.get(`${API}${path}`);
        setData(res.data);
      } catch (e) {
        // swallow — backend may be starting
      } finally {
        if (!stopped.current) timer = setTimeout(tick, interval);
      }
    };
    tick();
    return () => {
      stopped.current = true;
      if (timer) clearTimeout(timer);
    };
  }, [path, interval]);
  return data;
}

export default function useMetrics() {
  const metrics = usePoll("/metrics", 500, {});
  const buffer = usePoll("/buffer/state", 300, {});
  const scheduler = usePoll("/scheduler/state", 500, { queues: { HIGH: [], MEDIUM: [], LOW: [] } });
  const sync = usePoll("/sync/state", 300, {});
  const [frame, setFrame] = useState(null);

  useEffect(() => {
    let stop = false;
    let timer;
    const fetchFrame = async () => {
      if (stop) return;
      try {
        const res = await axios.get(`${API}/frame`);
        if (res.data?.frame) setFrame(res.data.frame);
      } catch (e) {}
      if (!stop) timer = setTimeout(fetchFrame, 100);
    };
    fetchFrame();
    return () => { stop = true; if (timer) clearTimeout(timer); };
  }, []);

  const api = {
    setDelay: (ms) => axios.post(`${API}/control/delay`, { ms }),
    webcam: (action) => axios.post(`${API}/control/webcam`, { action }),
    load: (action) => axios.post(`${API}/control/load`, { action }),
    scenario: (name) => axios.post(`${API}/scenario`, { name }),
  };

  return { metrics, buffer, scheduler, sync, frame, api };
}
