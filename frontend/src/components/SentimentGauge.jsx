import React from 'react';
import { MessageSquareText, Smile, Meh, Frown } from 'lucide-react';

export default function SentimentGauge({ sentiment, onInvestigate }) {
  if (!sentiment) return null;

  const { overall, score, breakdown = {}, column_analyzed, sample_insights = [] } = sentiment;
  const pos = breakdown.positive || 0;
  const neu = breakdown.neutral || 0;
  const neg = breakdown.negative || 0;
  const total = pos + neu + neg || 1;

  const posPct = Math.round((pos / total) * 100);
  const neuPct = Math.round((neu / total) * 100);
  const negPct = Math.round((neg / total) * 100);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
            <MessageSquareText size={15} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-slate-900 uppercase tracking-tight">Customer Sentiment</h4>
              <span className="text-[10.5px] font-bold px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200 capitalize">
                {overall}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Analyzed text column: <span className="font-mono text-slate-800 font-semibold">{column_analyzed}</span>
            </p>
          </div>
        </div>

        <div className="text-right">
          <div className="text-[11px] text-slate-500">Net Sentiment Score</div>
          <div className="text-base font-bold text-slate-900 font-mono">
            {score > 0 ? `+${score}` : score}
          </div>
        </div>
      </div>

      {/* Progress Breakdown Bar */}
      <div className="flex flex-col gap-1.5">
        <div className="h-2.5 w-full bg-slate-100 rounded-full overflow-hidden flex">
          <div style={{ width: `${posPct}%` }} className="bg-slate-800 h-full transition-all duration-300" title={`Positive: ${posPct}%`} />
          <div style={{ width: `${neuPct}%` }} className="bg-slate-400 h-full transition-all duration-300" title={`Neutral: ${neuPct}%`} />
          <div style={{ width: `${negPct}%` }} className="bg-slate-300 h-full transition-all duration-300" title={`Negative: ${negPct}%`} />
        </div>

        <div className="flex items-center justify-between text-xs text-slate-600 px-0.5 font-medium">
          <span className="flex items-center gap-1 text-slate-800 font-semibold">
            <Smile size={12} />
            <span>Positive {posPct}% ({pos})</span>
          </span>
          <span className="flex items-center gap-1 text-slate-600">
            <Meh size={12} />
            <span>Neutral {neuPct}% ({neu})</span>
          </span>
          <span className="flex items-center gap-1 text-slate-600">
            <Frown size={12} />
            <span>Negative {negPct}% ({neg})</span>
          </span>
        </div>
      </div>

      {/* Sample Insights */}
      {sample_insights && sample_insights.length > 0 && (
        <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
          <span className="text-[10.5px] uppercase font-bold text-slate-500 tracking-wider block mb-1.5">
            Representative Customer Feedback
          </span>
          <ul className="flex flex-col gap-1 text-xs text-slate-700">
            {sample_insights.map((insight, idx) => (
              <li key={idx} className="flex items-start gap-1.5 leading-relaxed">
                <span className="text-slate-400 mt-0.5">&bull;</span>
                <span>{insight}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
