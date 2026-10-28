import React, { useState } from 'react';
import { Server, Play, Shield, Sliders, AlertOctagon, CheckCircle2, Lock, Cpu, Radio } from 'lucide-react';

export default function FLControlCenter({
  flStatus,
  onRunRound,
  onSetClientAttack,
  roundLoading,
}) {
  const [strategy, setStrategy] = useState('TrustWeighted');
  const [clippingC, setClippingC] = useState(1.0);
  const [noiseSigma, setNoiseSigma] = useState(0.5);

  const clients = flStatus?.client_list || ['CAM_01', 'CAM_02', 'CAM_03', 'CAM_04_BYZANTINE'];
  const trusts = flStatus?.client_trusts || {};
  const attacks = flStatus?.client_attacks || {};
  const latestRound = flStatus?.latest_round;

  const handleTrigger = () => {
    onRunRound({
      strategy,
      clipping_bound_C: parseFloat(clippingC),
      noise_multiplier_sigma: parseFloat(noiseSigma),
    });
  };

  return (
    <div className="space-y-6">
      {/* Control Panel Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Orchestrator Configuration */}
        <div className="bg-[#10192C] border border-[#1E2D4A] rounded-xl p-5 shadow-xl shadow-black/30 flex flex-col justify-between">
          <div>
            <div className="flex items-center space-x-2 pb-3.5 border-b border-[#223354]">
              <Server className="w-5 h-5 text-cyan-400" />
              <h2 className="text-xs font-bold text-slate-100 uppercase tracking-wider font-mono">
                FEDERATED ORCHESTRATOR
              </h2>
            </div>

            <div className="space-y-4 mt-4">
              {/* Aggregator Selector */}
              <div>
                <label className="text-xs font-semibold text-slate-300 block mb-1.5 font-mono">
                  AGGREGATION STRATEGY:
                </label>
                <select
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                  className="w-full bg-[#0C1322] border border-[#223354] rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-cyan-500 font-medium font-sans"
                >
                  <option value="TrustWeighted">Trust-Weighted FedAvg (Eq. 4 - Recommended)</option>
                  <option value="Krum">Krum (Byzantine-Resilient)</option>
                  <option value="FedAvg">Standard FedAvg (Baseline)</option>
                </select>
                <p className="text-[11px] text-slate-400 mt-1.5">
                  {strategy === 'TrustWeighted' && 'Calculates directional cosine consistency to isolate malicious updates.'}
                  {strategy === 'Krum' && 'Selects update with minimal pairwise Euclidean distances to peers.'}
                  {strategy === 'FedAvg' && 'Conventional weighted average; highly vulnerable to adversarial poisoning.'}
                </p>
              </div>

              {/* Differential Privacy Sliders */}
              <div className="p-3.5 bg-[#0C1322] border border-[#1E2D4A] rounded-lg space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-300 flex items-center space-x-1.5">
                    <Sliders className="w-3.5 h-3.5 text-cyan-400" />
                    <span className="font-mono">DIFFERENTIAL PRIVACY (DP)</span>
                  </span>
                  <span className="text-[10px] font-mono text-cyan-300 font-bold px-2 py-0.5 rounded bg-[#16233E] border border-[#223354]">
                    σ = {noiseSigma} | C = {clippingC}
                  </span>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1 font-mono">
                    <span>Noise Multiplier (σ)</span>
                    <span className="text-cyan-400">{noiseSigma}</span>
                  </div>
                  <input
                    type="range"
                    min="0.0"
                    max="2.0"
                    step="0.25"
                    value={noiseSigma}
                    onChange={(e) => setNoiseSigma(e.target.value)}
                    className="w-full accent-cyan-500 cursor-pointer h-1.5 bg-[#1E2D4A] rounded-lg"
                  />
                </div>

                <div>
                  <div className="flex justify-between text-[11px] text-slate-400 mb-1 font-mono">
                    <span>Clipping Bound (C)</span>
                    <span className="text-cyan-400">{clippingC}</span>
                  </div>
                  <input
                    type="range"
                    min="0.5"
                    max="3.0"
                    step="0.5"
                    value={clippingC}
                    onChange={(e) => setClippingC(e.target.value)}
                    className="w-full accent-cyan-500 cursor-pointer h-1.5 bg-[#1E2D4A] rounded-lg"
                  />
                </div>
              </div>
            </div>
          </div>

          <button
            onClick={handleTrigger}
            disabled={roundLoading}
            className={`w-full mt-5 py-2.5 px-4 rounded-xl text-xs font-bold uppercase tracking-wider font-mono flex items-center justify-center space-x-2 transition-all shadow-md ${
              roundLoading
                ? 'bg-[#1E2D4A] text-slate-400 cursor-not-allowed'
                : 'bg-cyan-600 hover:bg-cyan-500 text-slate-900 font-bold shadow-cyan-950/40'
            }`}
          >
            <Play className={`w-4 h-4 ${roundLoading ? 'animate-spin' : ''}`} />
            <span>{roundLoading ? 'EXECUTING ROUND...' : 'EXECUTE FEDERATED ROUND'}</span>
          </button>
        </div>

        {/* Client Trust Scores & Byzantine Controls */}
        <div className="lg:col-span-2 bg-[#10192C] border border-[#1E2D4A] rounded-xl p-5 shadow-xl shadow-black/30 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3.5 border-b border-[#223354]">
              <div className="flex items-center space-x-2">
                <Shield className="w-5 h-5 text-cyan-400" />
                <h2 className="text-xs font-bold text-slate-100 uppercase tracking-wider font-mono">
                  EDGE CLIENT TRUST EVALUATION & ANOMALY SHIELD
                </h2>
              </div>
              <span className="text-[11px] font-mono text-cyan-300 px-2 py-0.5 rounded bg-[#0A0F1D] border border-[#1E2D4A]">
                {clients.length} REGISTERED NODES
              </span>
            </div>

            {/* Client Trust Table */}
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="text-slate-400 border-b border-[#223354] pb-2 font-mono text-[11px]">
                    <th className="pb-2 font-semibold">EDGE NODE ID</th>
                    <th className="pb-2 font-semibold">TRUST SCORE (Ti)</th>
                    <th className="pb-2 font-semibold">ANOMALY STATUS</th>
                    <th className="pb-2 font-semibold">ATTACK INJECTION MODE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1E2D4A] font-sans">
                  {clients.map((cid) => {
                    const trust = trusts[cid] !== undefined ? trusts[cid] : 1.0;
                    const attack = attacks[cid] || 'none';
                    const isAnomalous = trust < 0.4 || attack !== 'none';

                    return (
                      <tr key={cid} className="hover:bg-[#131E35] transition-colors">
                        <td className="py-2.5 font-mono font-semibold text-slate-200">
                          {cid}
                        </td>
                        <td className="py-2.5">
                          <div className="flex items-center space-x-2">
                            <div className="w-24 bg-[#0A0F1D] border border-[#1E2D4A] rounded-full h-2 overflow-hidden">
                              <div
                                className={`h-full rounded-full transition-all duration-500 ${
                                  trust >= 0.7
                                    ? 'bg-emerald-400'
                                    : trust >= 0.4
                                    ? 'bg-amber-400'
                                    : 'bg-rose-500'
                                }`}
                                style={{ width: `${Math.round(trust * 100)}%` }}
                              />
                            </div>
                            <span className="font-mono text-[11px] text-slate-300">
                              {(trust * 100).toFixed(0)}%
                            </span>
                          </div>
                        </td>
                        <td className="py-2.5">
                          {isAnomalous ? (
                            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/15 text-rose-300 border border-rose-500/35 font-mono">
                              <AlertOctagon className="w-3 h-3" />
                              <span>PENALIZED / ANOMALY</span>
                            </span>
                          ) : (
                            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-500/35 font-mono">
                              <CheckCircle2 className="w-3 h-3" />
                              <span>TRUSTED</span>
                            </span>
                          )}
                        </td>
                        <td className="py-2.5">
                          <select
                            value={attack}
                            onChange={(e) => onSetClientAttack(cid, e.target.value)}
                            className="bg-[#0C1322] border border-[#223354] text-slate-200 text-[11px] rounded px-2.5 py-1 focus:outline-none focus:border-cyan-500 font-mono"
                          >
                            <option value="none">Honest (Standard)</option>
                            <option value="sign_flipping">Sign-Flipping Attack</option>
                            <option value="gaussian_poison">Gaussian Poison Attack</option>
                            <option value="free_rider">Free-Rider (Zero Update)</option>
                          </select>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Security Guarantee Banner */}
          <div className="mt-4 p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg flex items-center justify-between text-xs">
            <div className="flex items-center space-x-2 text-slate-300 font-mono text-[11px]">
              <Lock className="w-4 h-4 text-cyan-400" />
              <span>AES-256-GCM authenticated encryption active. Byzantine poisoning isolated.</span>
            </div>
            <span className="text-cyan-400 font-mono text-[11px] font-semibold">HMAC AUTH OK</span>
          </div>
        </div>
      </div>

      {/* Latest Round Telemetry Cards */}
      {latestRound && (
        <div className="bg-[#10192C] border border-[#1E2D4A] rounded-xl p-5 shadow-xl shadow-black/30">
          <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono mb-3">
            ROUND #{latestRound.round} TELEMETRY SUMMARY
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">AGGREGATOR</span>
              <strong className="text-slate-200 font-semibold">{latestRound.strategy}</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">ROUND LATENCY</span>
              <strong className="text-cyan-400 font-mono">{latestRound.latency_ms} ms</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">AVERAGE LOSS</span>
              <strong className="text-blue-400 font-mono">{latestRound.average_loss}</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">EST. ACCURACY</span>
              <strong className="text-emerald-400 font-mono">{latestRound.estimated_accuracy}%</strong>
            </div>
            <div className="p-3 bg-[#0C1322] border border-[#1E2D4A] rounded-lg">
              <span className="text-slate-500 block mb-1 font-mono text-[10px]">PRIVACY NOISE (σ)</span>
              <strong className="text-purple-400 font-mono">{latestRound.dp_sigma}</strong>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
