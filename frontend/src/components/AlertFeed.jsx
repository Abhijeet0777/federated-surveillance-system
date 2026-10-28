import React from 'react';
import { AlertTriangle, ShieldAlert, Users, Briefcase, Clock, Eye, ChevronRight, Bell } from 'lucide-react';

export default function AlertFeed({ alerts, onSelectAlertForXAI }) {
  const getSeverityBadge = (severity, score) => {
    if (score >= 85 || severity === 'CRITICAL') {
      return (
        <span className="px-2 py-0.5 text-[10px] font-bold bg-rose-500/15 text-rose-300 border border-rose-500/40 rounded-full font-mono animate-pulse">
          CRITICAL ({score})
        </span>
      );
    }
    if (score >= 70 || severity === 'HIGH') {
      return (
        <span className="px-2 py-0.5 text-[10px] font-bold bg-amber-500/15 text-amber-300 border border-amber-500/40 rounded-full font-mono">
          HIGH ({score})
        </span>
      );
    }
    return (
      <span className="px-2 py-0.5 text-[10px] font-bold bg-cyan-500/15 text-cyan-300 border border-cyan-500/40 rounded-full font-mono">
        MEDIUM ({score})
      </span>
    );
  };

  const getEventIcon = (type) => {
    if (type.includes('Trespass')) return <ShieldAlert className="w-4 h-4 text-rose-400" />;
    if (type.includes('Crowd')) return <Users className="w-4 h-4 text-cyan-400" />;
    if (type.includes('Abandoned') || type.includes('Luggage')) return <Briefcase className="w-4 h-4 text-amber-400" />;
    return <AlertTriangle className="w-4 h-4 text-yellow-400" />;
  };

  return (
    <div className="bg-[#10192C] border border-[#1E2D4A] rounded-xl overflow-hidden shadow-xl shadow-black/30 flex flex-col h-full">
      {/* Header Bar */}
      <div className="px-4 py-3 bg-[#16233E] border-b border-[#223354] flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Bell className="w-4 h-4 text-cyan-400" />
          <h2 className="text-xs font-bold text-slate-100 uppercase tracking-wider font-mono">
            SUSPICIOUS EVENT STREAM
          </h2>
        </div>
        <span className="text-[11px] font-mono text-cyan-300 font-semibold px-2 py-0.5 rounded bg-[#0A0F1D] border border-[#1E2D4A]">
          {alerts.length} ALERTS
        </span>
      </div>

      {/* Alert Feed Body */}
      <div className="overflow-y-auto max-h-[580px] p-3 space-y-2.5">
        {alerts.length === 0 ? (
          <div className="py-14 text-center text-slate-500">
            <ShieldAlert className="w-8 h-8 mx-auto mb-2 text-slate-600 opacity-60" />
            <p className="text-xs font-mono tracking-wider">ALL SECTORS SECURE • ZERO ANOMALIES</p>
            <p className="text-[11px] text-slate-500 mt-1">Use camera anomaly triggers to simulate security events.</p>
          </div>
        ) : (
          alerts.map((alert) => (
            <div
              key={alert.alert_id}
              className="p-3 bg-[#0C1322] hover:bg-[#131E35] border border-[#1E2D4A] hover:border-[#2C426B] rounded-lg transition-all shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center space-x-2.5">
                  <div className="p-1.5 bg-[#16233E] border border-[#223354] rounded-md">
                    {getEventIcon(alert.event_type)}
                  </div>
                  <div>
                    <h3 className="text-xs font-bold text-slate-200">
                      {alert.event_type}
                    </h3>
                    <div className="flex items-center space-x-2 text-[10px] text-slate-400 mt-0.5 font-mono">
                      <span className="text-cyan-400 font-semibold">{alert.camera_id}</span>
                      <span>•</span>
                      <span>Conf: {Math.round(alert.confidence * 100)}%</span>
                      <span>•</span>
                      <span className="flex items-center space-x-1">
                        <Clock className="w-2.5 h-2.5" />
                        <span>{new Date(alert.timestamp * 1000).toLocaleTimeString()}</span>
                      </span>
                    </div>
                  </div>
                </div>
                {getSeverityBadge(alert.severity, alert.risk_score)}
              </div>

              <p className="text-xs text-slate-300 mt-2 font-sans leading-relaxed">
                {alert.description}
              </p>

              {/* Explainable AI Trigger Button */}
              <div className="mt-2.5 pt-2 border-t border-[#1E2D4A] flex items-center justify-between">
                <span className="text-[10px] text-slate-500 font-mono">
                  XAI: Grad-CAM Saliency Ready
                </span>
                <button
                  onClick={() => onSelectAlertForXAI(alert)}
                  className="flex items-center space-x-1 px-2.5 py-1 rounded-md text-xs font-semibold bg-cyan-500/15 text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500 hover:text-slate-900 transition-all shadow-sm"
                >
                  <Eye className="w-3.5 h-3.5" />
                  <span>Inspect Visual XAI</span>
                  <ChevronRight className="w-3 h-3" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
