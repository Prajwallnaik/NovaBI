import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, Cpu, Database, CheckCircle2, Wrench, ShieldCheck } from 'lucide-react';
import MarkdownRenderer from './MarkdownRenderer';

export default function DashboardExplanation({ explanation, dataProfile }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between text-left cursor-pointer"
      >
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-700">
            <Cpu size={14} />
          </div>
          <div>
            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-tight">
              Multi-Agent Architecture & Pipeline Trace
            </h4>
            <p className="text-xs text-slate-500">Autonomous data profiling, cleaning, modeling, and synthesis trace</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 font-medium hidden sm:inline">
            {open ? 'Collapse details' : 'View trace'}
          </span>
          <ChevronDown size={14} className={`text-slate-500 transform transition-transform duration-200 ${open ? 'rotate-180' : ''}`} />
        </div>
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden mt-3 pt-3 border-t border-slate-100 flex flex-col gap-3"
          >
            {/* Multi-agent pipeline step flow */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5 text-xs">
              <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                <div className="flex items-center gap-1.5 text-slate-800 font-bold mb-1 text-[11px]">
                  <Database size={13} className="text-slate-600" />
                  <span>1. Profiling & Cleaning</span>
                </div>
                <p className="text-[11px] text-slate-500">Type inference, null isolation, normalization</p>
              </div>

              <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                <div className="flex items-center gap-1.5 text-slate-800 font-bold mb-1 text-[11px]">
                  <CheckCircle2 size={13} className="text-slate-600" />
                  <span>2. KPI Discovery</span>
                </div>
                <p className="text-[11px] text-slate-500">Heuristic variance & impact scoring</p>
              </div>

              <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                <div className="flex items-center gap-1.5 text-slate-800 font-bold mb-1 text-[11px]">
                  <Wrench size={13} className="text-slate-600" />
                  <span>3. Trends & Anomaly</span>
                </div>
                <p className="text-[11px] text-slate-500">IQR, Z-Score boundary, linear forecasting</p>
              </div>

              <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                <div className="flex items-center gap-1.5 text-slate-800 font-bold mb-1 text-[11px]">
                  <ShieldCheck size={13} className="text-slate-600" />
                  <span>4. Exec Synthesis</span>
                </div>
                <p className="text-[11px] text-slate-500">Deterministic verification & executive briefing</p>
              </div>
            </div>

            {explanation && (
              <div className="text-xs text-slate-700 leading-relaxed bg-slate-50 p-3 rounded-lg border border-slate-200">
                <MarkdownRenderer content={explanation} />
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
