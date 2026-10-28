import React from 'react';
import { Shield, Eye, Cpu, Lock, Activity, Server, Radio } from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, wsConnected, telemetry }) {
  return (
    <header className="bg-[#0D1527]/95 backdrop-blur-md border-b border-[#1E2D4A] sticky top-0 z-40 px-6 py-3 shadow-md">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Title and SOC Branding */}
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-cyan-500/10 border border-cyan-500/30 rounded-lg text-cyan-400 shadow-sm shadow-cyan-950/40">
            <Shield className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center space-x-2.5">
              <h1 className="text-base font-bold text-slate-100 tracking-wider uppercase font-mono">
                SOC-INTELLIGENCE // FEDERATED SURVEILLANCE
              </h1>
              <span className="px-2 py-0.5 text-[10px] font-bold bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 rounded font-mono tracking-widest">
                MIDNIGHT NAVY + SLATE
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Edge Intelligence • Differential Privacy • Trust-Weighted Aggregation • Grad-CAM XAI
            </p>
          </div>
        </div>

        {/* Live System Telemetry Badges */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="flex items-center space-x-1.5 px-3 py-1 rounded bg-[#10192C] border border-[#223354] shadow-sm">
            <span className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-emerald-400 animate-ping' : 'bg-rose-500'}`} />
            <span className="text-slate-300 font-mono text-[11px] font-medium">
              {wsConnected ? 'WS LIVE (10 FPS)' : 'OFFLINE'}
            </span>
          </div>

          <div className="flex items-center space-x-1.5 px-3 py-1 rounded bg-[#10192C] border border-[#223354] text-slate-300 font-mono text-[11px]">
            <Lock className="w-3.5 h-3.5 text-cyan-400" />
            <span>AES-256-GCM</span>
          </div>

          <div className="flex items-center space-x-1.5 px-3 py-1 rounded bg-[#10192C] border border-[#223354] text-slate-300 font-mono text-[11px]">
            <Eye className="w-3.5 h-3.5 text-amber-400" />
            <span>GRAD-CAM XAI</span>
          </div>

          <div className="flex items-center space-x-1.5 px-3 py-1 rounded bg-[#10192C] border border-[#223354] text-slate-300 font-mono text-[11px]">
            <Cpu className="w-3.5 h-3.5 text-purple-400" />
            <span>SAVINGS: <strong className="text-cyan-300">{telemetry.average_compute_saved_percent || 0}%</strong></span>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav className="flex space-x-2 mt-3 pt-2.5 border-t border-[#1E2D4A]/70">
        {[
          { id: 'surveillance', label: 'Live Surveillance & Alert Stream', icon: Activity },
          { id: 'federated', label: 'Federated Learning & Trust Hub', icon: Server },
          { id: 'analytics', label: 'Visual Analysis & Experimental Results', icon: Cpu },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                isActive
                  ? 'bg-[#1E2D4A] text-cyan-300 border border-cyan-500/40 shadow-sm shadow-cyan-950/50'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-[#131E35] border border-transparent'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>
    </header>
  );
}
