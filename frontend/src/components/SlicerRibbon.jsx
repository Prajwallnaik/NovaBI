import React from 'react';
import { Filter, X, Check } from 'lucide-react';

export default function SlicerRibbon({
  categories = [],
  selectedCategory,
  onSelectCategory,
  metricFilter,
  onSelectMetricFilter,
  metrics = [],
  totalCount,
  filteredCount
}) {
  const hasActiveFilters = Boolean(selectedCategory || (metricFilter && metricFilter !== 'all'));

  return (
    <div className="bg-white border border-slate-200 rounded-xl px-4 py-2.5 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
      {/* Left: Slicers Label & Slicer Pills */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex items-center gap-1.5 text-slate-500 font-bold uppercase tracking-wider text-[11px] pr-2 border-r border-slate-200">
          <Filter size={13} className="text-slate-700" />
          <span>Slicers</span>
        </div>

        {/* Metric Type Slicer */}
        <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded-lg border border-slate-200">
          {[
            { id: 'all', label: 'All Metrics' },
            { id: 'revenue', label: 'Revenue & Sales' },
            { id: 'volume', label: 'Units & Volume' },
            { id: 'profit', label: 'Profitability' },
          ].map((m) => {
            const active = (metricFilter || 'all') === m.id;
            return (
              <button
                key={m.id}
                onClick={() => onSelectMetricFilter?.(m.id)}
                className={`px-2.5 py-1 rounded-md text-[11.5px] font-medium transition-all cursor-pointer ${
                  active
                    ? 'bg-white text-slate-900 shadow-2xs font-bold'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {m.label}
              </button>
            );
          })}
        </div>

        {/* Dimension Category Slicers (if available) */}
        {categories && categories.length > 0 && (
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-slate-400 text-[11px] font-medium">Dimension:</span>
            <button
              onClick={() => onSelectCategory?.(null)}
              className={`px-2.5 py-1 rounded-lg text-[11.5px] font-medium transition-all cursor-pointer border ${
                !selectedCategory
                  ? 'bg-slate-900 text-white border-slate-900 shadow-2xs font-bold'
                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
              }`}
            >
              All Segments
            </button>

            {categories.slice(0, 6).map((cat) => {
              const active = selectedCategory === cat;
              return (
                <button
                  key={cat}
                  onClick={() => onSelectCategory?.(active ? null : cat)}
                  className={`px-2.5 py-1 rounded-lg text-[11.5px] font-medium transition-all cursor-pointer border flex items-center gap-1 ${
                    active
                      ? 'bg-slate-900 text-white border-slate-900 shadow-2xs font-bold'
                      : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  {active && <Check size={11} strokeWidth={2.5} />}
                  <span>{cat}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Right: Reset Filter Pill & Status */}
      <div className="flex items-center gap-2.5 self-end md:self-center">
        {hasActiveFilters && (
          <button
            onClick={() => {
              onSelectCategory?.(null);
              onSelectMetricFilter?.('all');
            }}
            className="flex items-center gap-1 text-[11px] font-semibold text-rose-600 hover:text-rose-700 hover:bg-rose-50 px-2 py-1 rounded-md transition-colors cursor-pointer"
          >
            <X size={12} />
            <span>Reset Slicers</span>
          </button>
        )}

        <div className="text-[11px] text-slate-500 font-medium">
          Showing <span className="font-bold text-slate-800">{filteredCount ?? totalCount ?? 0}</span> records
        </div>
      </div>
    </div>
  );
}
