import React, { useState, useEffect, useRef } from 'react';
import Navbar from './components/Navbar';
import CameraGrid from './components/CameraGrid';
import AlertFeed from './components/AlertFeed';
import ExplainabilityModal from './components/ExplainabilityModal';
import FLControlCenter from './components/FLControlCenter';
import AnalyticsCharts from './components/AnalyticsCharts';

export default function App() {
  const [activeTab, setActiveTab] = useState('surveillance');
  const [wsConnected, setWsConnected] = useState(false);
  const [cameras, setCameras] = useState([]);
  const [frames, setFrames] = useState({});
  const [alerts, setAlerts] = useState([]);
  const [telemetry, setTelemetry] = useState({});
  const [flStatus, setFlStatus] = useState(null);
  const [benchmarkData, setBenchmarkData] = useState(null);
  const [roundLoading, setRoundLoading] = useState(false);

  // Selected alert for Grad-CAM modal
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [explanationImage, setExplanationImage] = useState(null);

  const wsRef = useRef(null);

  // 1. Initial Data Fetching
  const fetchCameras = async () => {
    try {
      const res = await fetch('/api/cameras');
      if (res.ok) setCameras(await res.json());
    } catch (e) {
      console.error('Failed to fetch cameras', e);
    }
  };

  const fetchAlerts = async () => {
    try {
      const res = await fetch('/api/alerts?limit=50');
      if (res.ok) setAlerts(await res.json());
    } catch (e) {
      console.error('Failed to fetch alerts', e);
    }
  };

  const fetchFLStatus = async () => {
    try {
      const res = await fetch('/api/federated/status');
      if (res.ok) setFlStatus(await res.json());
    } catch (e) {
      console.error('Failed to fetch FL status', e);
    }
  };

  const fetchTelemetry = async () => {
    try {
      const res = await fetch('/api/telemetry');
      if (res.ok) setTelemetry(await res.json());
    } catch (e) {
      console.error('Failed to fetch telemetry', e);
    }
  };

  const fetchBenchmark = async () => {
    try {
      const res = await fetch('/api/benchmark/results');
      if (res.ok) {
        const data = await res.json();
        if (data.figure_2_privacy_utility) setBenchmarkData(data);
      }
    } catch (e) {
      console.error('Failed to fetch benchmark', e);
    }
  };

  useEffect(() => {
    fetchCameras();
    fetchAlerts();
    fetchFLStatus();
    fetchTelemetry();
    fetchBenchmark();

    const interval = setInterval(() => {
      fetchTelemetry();
    }, 4000);
    return () => clearInterval(interval);
  }, []);

  // 2. WebSocket for Real-Time Streaming
  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/live`;
    let ws;

    const connectWS = () => {
      ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const packet = JSON.parse(event.data);
          if (packet.type === 'CAMERA_STREAM_UPDATE') {
            if (packet.frames) setFrames(packet.frames);
            if (packet.new_alerts && packet.new_alerts.length > 0) {
              setAlerts((prev) => [...packet.new_alerts, ...prev].slice(0, 80));
            }
          }
        } catch (e) {
          console.error('WS Parse Error', e);
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        // Reconnect after 2s
        setTimeout(connectWS, 2000);
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connectWS();

    return () => {
      if (ws) ws.close();
    };
  }, []);

  // 3. Handlers
  const handleInjectEvent = async (cameraId, eventType) => {
    try {
      await fetch(`/api/cameras/${cameraId}/inject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event_type: eventType }),
      });
    } catch (e) {
      console.error('Failed to inject event', e);
    }
  };

  const handleRunRound = async (params) => {
    setRoundLoading(true);
    try {
      const res = await fetch('/api/federated/round', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      });
      if (res.ok) {
        await fetchFLStatus();
      }
    } catch (e) {
      console.error('Failed to run FL round', e);
    } finally {
      setRoundLoading(false);
    }
  };

  const handleSetClientAttack = async (clientId, attackType) => {
    try {
      await fetch('/api/federated/set-attack', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client_id: clientId, attack_type: attackType }),
      });
      await fetchFLStatus();
    } catch (e) {
      console.error('Failed to configure attack', e);
    }
  };

  const handleSelectAlertForXAI = async (alert) => {
    setSelectedAlert(alert);
    setExplanationImage(null);
    try {
      const res = await fetch(`/api/alerts/${alert.alert_id}/explanation`);
      if (res.ok) {
        const data = await res.json();
        setExplanationImage(data.explanation_image);
      }
    } catch (e) {
      console.error('Failed to fetch explanation visual', e);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0F1D] text-slate-100 flex flex-col font-sans soc-grid-bg">
      {/* Top Navbar */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        wsConnected={wsConnected}
        telemetry={telemetry}
      />

      {/* Main Content Area */}
      <main className="flex-1 p-6 max-w-7xl w-full mx-auto">
        {activeTab === 'surveillance' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <CameraGrid
                frames={frames}
                cameras={cameras}
                onInjectEvent={handleInjectEvent}
              />
            </div>
            <div className="lg:col-span-1">
              <AlertFeed
                alerts={alerts}
                onSelectAlertForXAI={handleSelectAlertForXAI}
              />
            </div>
          </div>
        )}

        {activeTab === 'federated' && (
          <FLControlCenter
            flStatus={flStatus}
            onRunRound={handleRunRound}
            onSetClientAttack={handleSetClientAttack}
            roundLoading={roundLoading}
          />
        )}

        {activeTab === 'analytics' && (
          <AnalyticsCharts benchmarkData={benchmarkData} />
        )}
      </main>

      {/* Grad-CAM Explainable AI Modal */}
      {selectedAlert && (
        <ExplainabilityModal
          alert={selectedAlert}
          explanationImage={explanationImage}
          onClose={() => setSelectedAlert(null)}
        />
      )}
    </div>
  );
}
