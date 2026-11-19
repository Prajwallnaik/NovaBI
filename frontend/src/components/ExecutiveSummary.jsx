import React from 'react';
import { motion } from 'framer-motion';
import { Briefcase, CheckCircle, Sparkles, Lightbulb } from 'lucide-react';
import MarkdownRenderer from './MarkdownRenderer';

export default function ExecutiveSummary({ summary, keyActions = [], onInvestigate }) {
  if (!summary && (!keyActions || keyActions.length === 0)) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="bg-white border border-[#E9E2D7] rounded-[24px] p-6 shadow-sm flex flex-col gap-5 relative overflow-hidden"
    >
      <div className="absolute top-0 right-0 w-64 h-32 bg-gradient-to-bl from-blue-50/50 via-purple-50/20 to-transparent pointer-events-none rounded-tr-[24px]" />

      {/* Header */}
      <div className="flex items-center justify-between border-b border-[#F0EAE1] pb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#FAF8F5] border border-[#E0DAD0] flex items-center justify-center text-[#1F1F1F] shadow-2xs">
            <Briefcase size={20} strokeWidth={1.75} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold text-[#1F1F1F]">Executive Summary & Strategic Briefing</h3>
              <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
                <Sparkles size={10} />
                <span>Multi-Agent Synthesis</span>
              </span>
            </div>
            <p className="text-xs text-[#7C6B5D]">Grounded overview compiled directly from uploaded data profiling and execution traces.</p>
          </div>
        </div>

        {onInvestigate && (
          <button
            onClick={() => onInvestigate("Summarize the most strategic opportunities and immediate risks in this dataset")}
            className="hidden sm:inline-flex items-center gap-1.5 text-xs font-semibold text-[#1F1F1F] bg-[#FAF8F5] hover:bg-[#F2ECE3] border border-[#E0DAD0] px-3.5 py-2 rounded-xl transition-colors cursor-pointer shadow-2xs"
          >
            <Lightbulb size={13} className="text-amber-600" />
            <span>Deep Dive in Chat</span>
          </button>
        )}
      </div>

      {/* Summary Content */}
      {summary && (
        <div className="text-[13.5px] leading-relaxed text-[#2C2825] px-1">
          <MarkdownRenderer content={summary} />
        </div>
      )}

      {/* Key Actionable Recommendations */}
      {keyActions && keyActions.length > 0 && (
        <div className="mt-2 pt-4 border-t border-[#F0EAE1]">
          <h4 className="text-xs font-bold uppercase tracking-wider text-[#7C6B5D] mb-3 flex items-center gap-1.5">
            <CheckCircle size={14} className="text-emerald-600" />
            <span>Actionable Business Insights & Next Steps</span>
          </h4>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {keyActions.map((action, idx) => (
              <div
                key={idx}
                className="bg-[#FAF8F5] border border-[#EAE3D8] rounded-xl p-3.5 flex flex-col justify-between hover:border-[#D5CABE] transition-colors"
              >
                <div className="flex items-start gap-2.5">
                  <span className="w-5 h-5 rounded-full bg-white border border-[#D5CABE] flex items-center justify-center text-[11px] font-bold text-[#1F1F1F] flex-shrink-0 mt-0.5 shadow-2xs">
                    {idx + 1}
                  </span>
                  <p className="text-xs text-[#1F1F1F] leading-snug font-medium">
                    {action}
                  </p>
                </div>

                {onInvestigate && (
                  <button
                    onClick={() => onInvestigate(`What are the step-by-step implementation tactics for: "${action}"?`)}
                    className="mt-3 text-[11px] font-semibold text-[#3b82f6] hover:text-[#2563eb] text-left self-start cursor-pointer"
                  >
                    Explore tactics &rarr;
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </motion.div>
  );
}

