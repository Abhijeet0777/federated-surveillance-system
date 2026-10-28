import React from 'react';
import { X, Eye, ShieldCheck, AlertTriangle, Layers, Info } from 'lucide-react';

export default function ExplainabilityModal({ alert, explanationImage, onClose }) {
  if (!alert) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-[#10192C] border border-[#2C426B] w-full max-w-3xl rounded-2xl overflow-hidden shadow-2xl shadow-black/80 flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="px-6 py-4 bg-[#16233E] border-b border-[#223354] flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 bg-cyan-500/10 border border-cyan-500/30 rounded-lg text-cyan-400">
              <Eye className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-base font-bold text-slate-100 font-mono">
                  EXPLAINABLE AI EVIDENCE (GRAD-CAM)
                </h3>
                <span className="px-2 py-0.5 text-xs font-mono bg-[#0A0F1D] text-cyan-300 border border-[#223354] rounded">
                  {alert.alert_id}
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Visual Gradient-weighted Class Activation Mapping for Operator Neural Verification
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-[#1E2D4A] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-5">
          {/* Visual Heatmap Frame */}
          <div className="relative aspect-video bg-[#070B14] rounded-xl overflow-hidden border border-[#223354] flex items-center justify-center">
            {explanationImage ? (
              <img
                src={explanationImage}
                alt="Grad-CAM Saliency Explanation"
                className="w-full h-full object-contain"
              />
            ) : (
              <div className="text-center text-slate-500 font-mono text-xs">
                GENERATING GRAD-CAM SALIENCY ATTRIBUTION MAP...
              </div>
            )}
            <div className="absolute bottom-2 left-2 bg-[#0A0F1D]/80 backdrop-blur-md px-3 py-1.5 rounded text-xs font-mono text-cyan-300 border border-[#223354]">
              LAYER: conv3 • TARGET CLASS: {alert.object_class?.toUpperCase()}
            </div>
          </div>

          {/* Details & Attribution Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">EVENT TYPE</span>
              <strong className="text-slate-200 font-semibold">{alert.event_type}</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">CAMERA SECTOR</span>
              <strong className="text-cyan-400 font-mono">{alert.camera_id}</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">SEVERITY / RISK</span>
              <strong className={`font-semibold font-mono ${alert.risk_score >= 80 ? 'text-rose-400' : 'text-amber-400'}`}>
                {alert.severity} ({alert.risk_score}/100)
              </strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">AI CONFIDENCE</span>
              <strong className="text-blue-400 font-mono">{Math.round(alert.confidence * 100)}%</strong>
            </div>
          </div>

          {/* Operator Interpretation Panel */}
          <div className="p-4 bg-cyan-950/20 border border-cyan-500/30 rounded-xl">
            <div className="flex items-start space-x-3">
              <Info className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-xs font-bold text-cyan-300 uppercase tracking-wider font-mono">
                  OPERATOR VERIFICATION SUMMARY
                </h4>
                <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                  {alert.description} The Grad-CAM heatmap above isolates feature gradients on the convolutional layer. Warm highlights confirm valid spatial entity attribution rather than sensor anomaly or background artifact.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3.5 bg-[#16233E] border-t border-[#223354] flex items-center justify-between">
          <span className="text-[11px] text-slate-400 font-mono">
            Evidence logged to immutable audit trail
          </span>
          <div className="flex items-center space-x-2">
            <button
              onClick={onClose}
              className="px-4 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#1E2D4A] rounded-lg transition-colors font-mono"
            >
              DISMISS
            </button>
            <button
              onClick={() => {
                window.alert("Security response dispatched for " + alert.alert_id);
                onClose();
              }}
              className="flex items-center space-x-1.5 px-4 py-1.5 text-xs font-bold bg-cyan-500 hover:bg-cyan-400 text-slate-900 rounded-lg transition-colors shadow-sm font-mono"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>DISPATCH RESPONSE</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
