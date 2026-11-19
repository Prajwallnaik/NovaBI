import React, { useState, useMemo } from 'react';
import { Table, Search, ArrowUpDown, ChevronLeft, ChevronRight, Download } from 'lucide-react';

export default function DataMatrixView({ columns = [], rows = [], onExport }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [sortCol, setSortCol] = useState(null);
  const [sortAsc, setSortAsc] = useState(true);
  const [page, setPage] = useState(0);
  const pageSize = 20;

  // Filter & Sort
  const filteredRows = useMemo(() => {
    let result = rows;
    if (searchTerm.trim()) {
      const q = searchTerm.toLowerCase();
      result = result.filter((row) =>
        Object.values(row).some((val) => String(val).toLowerCase().includes(q))
      );
    }
    if (sortCol) {
      result = [...result].sort((a, b) => {
        const valA = a[sortCol];
        const valB = b[sortCol];
        if (typeof valA === 'number' && typeof valB === 'number') {
          return sortAsc ? valA - valB : valB - valA;
        }
        return sortAsc
          ? String(valA || '').localeCompare(String(valB || ''))
          : String(valB || '').localeCompare(String(valA || ''));
      });
    }
    return result;
  }, [rows, searchTerm, sortCol, sortAsc]);

  // Compute column numeric bounds for in-cell data bars
  const numericBounds = useMemo(() => {
    const bounds = {};
    columns.forEach((col) => {
      const vals = rows.map((r) => r[col]).filter((v) => typeof v === 'number' && !isNaN(v));
      if (vals.length > rows.length * 0.5 && vals.length > 0) {
        bounds[col] = {
          min: Math.min(...vals),
          max: Math.max(...vals),
          isNumeric: true,
        };
      }
    });
    return bounds;
  }, [columns, rows]);

  const totalPages = Math.ceil(filteredRows.length / pageSize) || 1;
  const pagedRows = filteredRows.slice(page * pageSize, (page + 1) * pageSize);

  const handleSort = (col) => {
    if (sortCol === col) {
      setSortAsc(!sortAsc);
    } else {
      setSortCol(col);
      setSortAsc(true);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden flex flex-col">
      {/* Top Table Control Bar */}
      <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/50">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-100 border border-slate-200 text-slate-700 flex items-center justify-center">
            <Table size={14} />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-900 tracking-tight uppercase">
              Data Matrix
            </h3>
            <p className="text-[11px] text-slate-500">
              Showing {filteredRows.length.toLocaleString()} of {rows.length.toLocaleString()} records &bull; In-cell conditional data bars
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Search box */}
          <div className="relative">
            <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search records..."
              value={searchTerm}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setPage(0);
              }}
              className="pl-8 pr-3 py-1.5 text-xs bg-white border border-slate-200 rounded-lg outline-none focus:border-slate-800 w-44 transition-all"
            />
          </div>

          {/* Export CSV button */}
          <button
            onClick={() => {
              if (rows.length === 0) return;
              const headers = columns.join(',');
              const csvContent = [headers, ...rows.map((r) => columns.map((c) => `"${r[c] ?? ''}"`).join(','))].join('\n');
              const blob = new Blob([csvContent], { type: 'text/csv' });
              const url = URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.href = url;
              a.download = `matrix_export_${Date.now()}.csv`;
              a.click();
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 rounded-lg transition-colors cursor-pointer"
          >
            <Download size={13} />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Interactive Table Container */}
      <div className="overflow-x-auto max-h-[500px]">
        <table className="min-w-full divide-y divide-slate-200 text-left text-xs font-sans">
          <thead className="bg-slate-100/70 sticky top-0 z-10 select-none">
            <tr>
              {columns.map((col) => {
                const isSorted = sortCol === col;
                return (
                  <th
                    key={col}
                    onClick={() => handleSort(col)}
                    className="px-4 py-2.5 text-[11px] font-bold text-slate-700 uppercase tracking-wider cursor-pointer hover:bg-slate-200/60 transition-colors whitespace-nowrap"
                  >
                    <div className="flex items-center gap-1.5">
                      <span>{col}</span>
                      <ArrowUpDown size={11} className={isSorted ? 'text-slate-900' : 'text-slate-400 opacity-60'} />
                    </div>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {pagedRows.map((row, rowIdx) => (
              <tr key={rowIdx} className="hover:bg-slate-50 transition-colors">
                {columns.map((col) => {
                  const val = row[col];
                  const numInfo = numericBounds[col];

                  // In-cell data bar formatting
                  let barWidth = 0;
                  if (numInfo && typeof val === 'number') {
                    const range = numInfo.max - numInfo.min || 1;
                    barWidth = Math.max(5, Math.min(100, Math.round(((val - numInfo.min) / range) * 100)));
                  }

                  return (
                    <td key={col} className="px-4 py-2 whitespace-nowrap relative text-slate-800">
                      {numInfo && typeof val === 'number' ? (
                        <div className="flex items-center justify-between gap-3 min-w-[120px]">
                          <span className="font-mono text-xs font-medium z-10">
                            {typeof val === 'number' ? val.toLocaleString() : val}
                          </span>
                          <div className="w-16 h-1.5 bg-slate-100 rounded-sm overflow-hidden flex-shrink-0">
                            <div
                              style={{ width: `${barWidth}%` }}
                              className="h-full bg-slate-700 rounded-sm"
                            />
                          </div>
                        </div>
                      ) : (
                        <span className="text-xs truncate block max-w-[200px]" title={String(val ?? '')}>
                          {val !== null && val !== undefined ? String(val) : '—'}
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500">
        <div>
          Showing page <span className="font-semibold text-slate-800">{page + 1}</span> of <span className="font-semibold text-slate-800">{totalPages}</span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            className="p-1 rounded border border-slate-200 bg-white text-slate-600 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-100 transition-colors"
          >
            <ChevronLeft size={14} />
          </button>
          <button
            onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={page >= totalPages - 1}
            className="p-1 rounded border border-slate-200 bg-white text-slate-600 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-100 transition-colors"
          >
            <ChevronRight size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
