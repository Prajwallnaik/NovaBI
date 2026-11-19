import React from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Lightbulb, ChevronRight, FileText } from 'lucide-react';
import MarkdownRenderer from './MarkdownRenderer';

export default function SmartNarrative({ summary, keyActions = [], onInvestigate }) {
  if (!summary && (!keyActions || keyActions.length === 0)) return null;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-100 border border-slate-200 text-slate-700 flex items-center justify-center">
            <FileText size={14} />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-900 tracking-tight uppercase">
              Executive Briefing & Summary
            </h3>
            <p className="text-[11px] text-slate-500">Synthesized across discovered KPIs, trends, and anomaly indicators</p>
          </div>
        </div>

        {onInvestigate && (
          <button
            onClick={() => onInvestigate("Deep dive into the executive summary findings and provide tactical next steps.")}
            className="text-[11.5px] font-semibold text-slate-700 hover:text-slate-900 flex items-center gap-1 cursor-pointer transition-colors"
          >
            <span>Analyze Details</span>
            <ChevronRight size={13} />
          </button>
        )}
      </div>

      {/* Main Narrative Text */}
      {summary && (
        <div className="text-[13px] leading-relaxed text-slate-700 px-0.5 [&_h2]:text-sm [&_h2]:font-bold [&_h2]:text-slate-900 [&_h3]:text-xs [&_h3]:font-bold [&_h3]:text-slate-800 [&_p]:mb-2 [&_ul]:mb-2 [&_strong]:text-slate-900 [&_strong]:font-bold">
          <MarkdownRenderer content={summary} />
        </div>
      )}

      {/* Actionable Recommendations Grid */}
      {keyActions && keyActions.length > 0 && (
        <div className="mt-1 pt-3 border-t border-slate-100">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2.5">
            Recommended Actions
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {keyActions.map((action, idx) => (
              <div
                key={idx}
                className="bg-slate-50 border border-slate-200 rounded-lg p-3 transition-all flex flex-col justify-between"
              >
                <div className="flex items-start gap-2.5">
                  <span className="w-5 h-5 rounded bg-slate-200 text-slate-700 flex items-center justify-center text-[11px] font-bold flex-shrink-0 mt-0.5">
                    {idx + 1}
                  </span>
                  <p className="text-xs text-slate-800 leading-snug font-medium">
                    {action}
                  </p>
                </div>

                {onInvestigate && (
                  <button
                    onClick={() => onInvestigate(`Provide an action plan and implementation roadmap for: "${action}"`)}
                    className="mt-2.5 text-[11px] font-medium text-slate-600 hover:text-slate-900 hover:underline text-left self-start cursor-pointer flex items-center gap-0.5"
                  >
                    <span>Analyze impact</span>
                    <ArrowRight size={11} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
