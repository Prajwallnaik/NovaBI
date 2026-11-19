import React from 'react';
import { FileSpreadsheet, CheckCircle } from 'lucide-react';

export default function DataProfileBadge({ profile }) {
  if (!profile) return null;

  const {
    filename,
    rows = 0,
    columns = 0,
    missing_cells = 0,
    missing_percentage = 0,
    duplicate_rows = 0,
    data_health_score = 100,
    cleaning_applied = []
  } = profile;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
      {/* File & Dimensions */}
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-700 flex-shrink-0">
          <FileSpreadsheet size={16} />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h4 className="text-xs font-bold text-slate-900 truncate max-w-[240px]">{filename}</h4>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200">
              {data_health_score}% Health Score
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            <span className="font-semibold text-slate-800">{rows.toLocaleString()}</span> rows &bull;{' '}
            <span className="font-semibold text-slate-800">{columns}</span> columns &bull;{' '}
            <span>{missing_cells === 0 ? 'Zero missing values' : `${missing_cells} missing (${missing_percentage}%)`}</span>
          </p>
        </div>
      </div>

      {/* Cleaning steps pill tags */}
      <div className="flex items-center gap-1.5 flex-wrap">
        {cleaning_applied.slice(0, 2).map((step, idx) => (
          <span
            key={idx}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-600 bg-slate-50 border border-slate-200 px-2 py-0.5 rounded-md"
          >
            <CheckCircle size={10} className="text-slate-500" />
            <span className="truncate max-w-[220px]">{step}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
