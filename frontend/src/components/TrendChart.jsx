import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, BarChart2, PieChart, Layers, Table, BarChart3 } from 'lucide-react';
import PlotlyChart from './PlotlyChart';

const CATEGORY_MAP = {
  trend: { label: 'Time Series', icon: TrendingUp },
  breakdown: { label: 'Category Breakdown', icon: BarChart2 },
  distribution: { label: 'Distribution', icon: Layers },
  comparison: { label: 'Comparison', icon: PieChart },
};

export default function TrendChart({ title, figure, category = 'trend', index = 0, onInvestigate }) {
  const [viewMode, setViewMode] = useState('chart'); // 'chart' | 'table'

  if (!figure) return null;

  const catMeta = CATEGORY_MAP[category] || CATEGORY_MAP.trend;
  const Icon = catMeta.icon;

  // Extract tabular data from Plotly figure traces if table view is requested
  const traces = figure.data || [];
  const hasTableData = traces.length > 0 && traces[0].x && traces[0].y;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: index * 0.05 }}
      className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs flex flex-col justify-between"
    >
      {/* Header */}
      <div className="flex items-center justify-between pb-2.5 mb-2 border-b border-slate-100 px-1">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold border uppercase tracking-wider text-slate-600 bg-slate-50 border-slate-200">
            <Icon size={10} />
            <span>{catMeta.label}</span>
          </span>
          <div>
            <h3 className="text-xs font-bold text-slate-900 tracking-tight">{title}</h3>
          </div>
        </div>

        {/* Action Toolbar on Visual Header */}
        <div className="flex items-center gap-1">
          {hasTableData && (
            <button
              onClick={() => setViewMode(viewMode === 'chart' ? 'table' : 'chart')}
              className={`p-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer border ${
                viewMode === 'table'
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
              title={viewMode === 'chart' ? 'Show as Table' : 'Show as Visual'}
            >
              {viewMode === 'chart' ? <Table size={13} /> : <BarChart3 size={13} />}
            </button>
          )}

          {onInvestigate && (
            <button
              onClick={() => onInvestigate(`Analyze drivers, anomalies, and patterns in the visual: "${title}"`)}
              className="p-1 rounded-md text-[11px] font-medium text-slate-600 bg-slate-50 border border-slate-200 hover:text-slate-900 hover:bg-slate-100 transition-colors cursor-pointer"
            >
              <span className="px-1">Analyze</span>
            </button>
          )}
        </div>
      </div>

      {/* Main Content: Chart or Table Projection */}
      {viewMode === 'chart' ? (
        <div className="min-h-[290px] w-full flex items-center justify-center">
          <PlotlyChart figure={figure} className="w-full h-full" />
        </div>
      ) : (
        <div className="min-h-[290px] max-h-[340px] overflow-auto custom-scrollbar border border-slate-100 rounded-lg">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 sticky top-0">
              <tr>
                <th className="px-3 py-2 font-bold text-slate-700 uppercase tracking-wider text-[10px]">Index / Category</th>
                <th className="px-3 py-2 font-bold text-slate-700 uppercase tracking-wider text-[10px]">Metric Value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {traces[0].x.map((xVal, idx) => (
                <tr key={idx} className="hover:bg-slate-50">
                  <td className="px-3 py-2 whitespace-nowrap text-slate-800 font-mono text-xs">{String(xVal)}</td>
                  <td className="px-3 py-2 whitespace-nowrap text-slate-900 font-mono text-xs font-semibold">
                    {typeof traces[0].y[idx] === 'number'
                      ? traces[0].y[idx].toLocaleString()
                      : String(traces[0].y[idx] ?? '—')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </motion.div>
  );
}
