import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, ChevronDown, CheckCircle2, ArrowRight } from 'lucide-react';

export default function AnomalyAlert({ anomalies = [], onInvestigate }) {
  const [expanded, setExpanded] = useState(false);

  if (!anomalies || anomalies.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
            <CheckCircle2 size={16} />
          </div>
          <div>
            <h4 className="text-xs font-bold text-slate-900">Zero Critical Outliers Detected</h4>
            <p className="text-xs text-slate-500">All numeric points conform to expected IQR variance boundaries.</p>
          </div>
        </div>
        <span className="text-xs font-medium text-slate-500">
          Normalized Distribution
        </span>
      </div>
    );
  }

  const displayed = expanded ? anomalies : anomalies.slice(0, 3);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-100">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
            <AlertTriangle size={15} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-slate-900 uppercase tracking-tight">
                Statistical Outlier Diagnostics
              </h4>
              <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">
                {anomalies.length} Flagged
              </span>
            </div>
            <p className="text-[11px] text-slate-500">Isolated via Interquartile Range (IQR) and absolute Z-scores (&gt;3.0)</p>
          </div>
        </div>

        {anomalies.length > 3 && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 text-[11px] font-semibold text-slate-600 hover:text-slate-900 px-2 py-1 rounded transition-colors cursor-pointer"
          >
            <span>{expanded ? 'Show less' : `View all (${anomalies.length})`}</span>
            <ChevronDown size={13} className={`transform transition-transform ${expanded ? 'rotate-180' : ''}`} />
          </button>
        )}
      </div>

      {/* Anomaly list */}
      <div className="flex flex-col gap-2">
        <AnimatePresence>
          {displayed.map((item, idx) => {
            const isHigh = item.severity === 'high';
            const sevBadge = isHigh
              ? 'bg-rose-50 text-rose-700 border-rose-200'
              : 'bg-slate-100 text-slate-700 border-slate-200';

            return (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 p-3 rounded-lg border border-slate-200 bg-slate-50/50 hover:bg-slate-50 transition-colors"
              >
                <div className="flex items-start gap-2.5 min-w-0">
                  <span className={`text-[9.5px] uppercase font-bold px-1.5 py-0.5 rounded border mt-0.5 flex-shrink-0 ${sevBadge}`}>
                    {item.severity}
                  </span>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-slate-900">
                      Column: <span className="font-mono text-slate-900 font-bold">{item.column}</span>
                    </p>
                    <p className="text-xs text-slate-600 mt-0.5 leading-snug">
                      {item.description}
                    </p>
                  </div>
                </div>

                {onInvestigate && (
                  <button
                    onClick={() =>
                      onInvestigate(
                        `Investigate root causes and potential data entry errors or drivers for the outlier in column "${item.column}": ${item.description}`
                      )
                    }
                    className="flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900 self-start sm:self-center flex-shrink-0 cursor-pointer transition-colors"
                  >
                    <span>Investigate</span>
                    <ArrowRight size={12} />
                  </button>
                )}
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>
    </div>
  );
}
