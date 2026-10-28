import React from 'react';
import { Video, Users, Briefcase, ShieldAlert, Cpu } from 'lucide-react';

export default function CameraGrid({ frames, cameras, onInjectEvent }) {
  const cameraList = [
    { id: 'CAM_01', name: 'CAM_01 • Perimeter Entrance', desc: 'Outer security fence and access driveway' },
    { id: 'CAM_02', name: 'CAM_02 • Restricted Server Vault', desc: 'High-security zone (Authorised Badge Only)' },
    { id: 'CAM_03', name: 'CAM_03 • Main Public Lobby', desc: 'Central atrium and visitor corridor' },
    { id: 'CAM_04', name: 'CAM_04 • Logistics Loading Dock', desc: 'Cargo receiving and vehicle bay' },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {cameraList.map((cam) => {
        const frameData = frames[cam.id];
        const camMeta = cameras.find((c) => c.camera_id === cam.id);
        const computeSaved = camMeta ? camMeta.compute_saved_percent : 42;

        return (
          <div
            key={cam.id}
            className="bg-[#10192C] border border-[#1E2D4A] rounded-xl overflow-hidden shadow-xl shadow-black/30 flex flex-col hover:border-[#2C426B] transition-all"
          >
            {/* Camera Header Bar */}
            <div className="px-4 py-2.5 bg-[#16233E] border-b border-[#223354] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Video className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-bold text-slate-100 uppercase tracking-wider font-mono">
                  {cam.name}
                </span>
              </div>
              <div className="flex items-center space-x-2 text-[11px] font-mono">
                <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-bold">
                  LIVE
                </span>
                <span className="text-slate-400">
                  Savings: <strong className="text-cyan-300 font-semibold">{computeSaved}%</strong>
                </span>
              </div>
            </div>

            {/* Video Feed Screen */}
            <div className="relative aspect-video bg-[#070B14] flex items-center justify-center overflow-hidden">
              {frameData && frameData.image ? (
                <img
                  src={frameData.image}
                  alt={`Live feed from ${cam.id}`}
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="flex flex-col items-center justify-center text-slate-600 space-y-2">
                  <Video className="w-8 h-8 animate-pulse text-slate-700" />
                  <span className="text-xs font-mono tracking-wider">ESTABLISHING ENCRYPTED FEED...</span>
                </div>
              )}

              {/* Edge HUD Overlays */}
              <div className="absolute top-2 left-2 bg-[#0A0F1D]/80 backdrop-blur-md px-2.5 py-1 rounded text-[10px] font-mono text-cyan-300 border border-[#223354] shadow-sm">
                EDGE NODE: ONLINE • YOLOV8 + OPENCV
              </div>
            </div>

            {/* Camera Event Simulation Controls */}
            <div className="px-3.5 py-2.5 bg-[#0D1527] border-t border-[#1E2D4A] flex flex-wrap items-center justify-between gap-2">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider font-mono">
                INJECT ANOMALY:
              </span>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => onInjectEvent(cam.id, 'trespassing')}
                  className="flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-semibold bg-rose-500/15 text-rose-300 border border-rose-500/35 hover:bg-rose-500/25 transition-colors shadow-sm"
                  title="Inject intruder breaching restricted zone"
                >
                  <ShieldAlert className="w-3 h-3" />
                  <span>Trespass</span>
                </button>
                <button
                  onClick={() => onInjectEvent(cam.id, 'abandoned_bag')}
                  className="flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/35 hover:bg-amber-500/25 transition-colors shadow-sm"
                  title="Inject unattended bag"
                >
                  <Briefcase className="w-3 h-3" />
                  <span>Unattended Bag</span>
                </button>
                <button
                  onClick={() => onInjectEvent(cam.id, 'crowd')}
                  className="flex items-center space-x-1 px-2.5 py-1 rounded-md text-[11px] font-semibold bg-cyan-500/15 text-cyan-300 border border-cyan-500/35 hover:bg-cyan-500/25 transition-colors shadow-sm"
                  title="Inject high crowd congestion"
                >
                  <Users className="w-3 h-3" />
                  <span>Crowd</span>
                </button>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
