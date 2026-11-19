import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import {
  LayoutDashboard,
  TrendingUp,
  AlertTriangle,
  RefreshCw,
  Loader2,
  Table,
  LineChart,
  Binary,
  ChevronRight,
  ArrowRight,
  BarChart3,
  MessageSquare
} from 'lucide-react';
import KpiCard from './KpiCard';
import TrendChart from './TrendChart';
import ForecastChart from './ForecastChart';
import AnomalyAlert from './AnomalyAlert';
import SentimentGauge from './SentimentGauge';
import SmartNarrative from './SmartNarrative';
import SlicerRibbon from './SlicerRibbon';
import DataMatrixView from './DataMatrixView';
import DashboardExplanation from './DashboardExplanation';
import DataProfileBadge from './DataProfileBadge';

export default function DashboardView({
  dashboardData,
  loading,
  session,
  onAskQuestion,
  onRefresh,
}) {
  const [activePage, setActivePage] = useState('canvas'); // 'canvas' | 'trends' | 'diagnostics' | 'matrix' | 'profiling'
  const [metricFilter, setMetricFilter] = useState('all'); // 'all' | 'revenue' | 'volume' | 'profit'
  const [selectedCategory, setSelectedCategory] = useState(null);

  // Loading Skeleton State
  if (loading) {
    return (
      <div className="flex-1 overflow-y-auto px-4 md:px-8 py-6 custom-scrollbar bg-[#f8fafc]">
        <div className="max-w-[1320px] w-full mx-auto flex flex-col gap-5">
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-100 animate-pulse" />
              <div className="flex flex-col gap-1.5">
                <div className="h-5 w-44 bg-slate-200 rounded animate-pulse" />
                <div className="h-3 w-64 bg-slate-100 rounded animate-pulse" />
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Loader2 size={16} className="animate-spin text-slate-600" />
              <span className="text-xs font-medium text-slate-600">Generating analytics...</span>
            </div>
          </div>

          <div className="h-12 bg-white border border-slate-200 rounded-xl animate-pulse" />
          <div className="h-44 bg-white border border-slate-200 rounded-xl animate-pulse" />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-32 bg-white border border-slate-200 rounded-xl animate-pulse" />
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="h-80 bg-white border border-slate-200 rounded-xl animate-pulse" />
            <div className="h-80 bg-white border border-slate-200 rounded-xl animate-pulse" />
          </div>
        </div>
      </div>
    );
  }

  if (!dashboardData) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 text-center bg-[#f8fafc]">
        <div className="w-14 h-14 rounded-xl bg-white border border-slate-200 flex items-center justify-center text-slate-400 mb-4 shadow-xs">
          <LayoutDashboard size={28} />
        </div>
        <h3 className="text-base font-bold text-slate-900">No Dashboard Loaded</h3>
        <p className="text-xs text-slate-500 max-w-sm mt-1 mb-6">
          Upload a CSV file to generate interactive metrics, trend analysis, forecasts, and data tables.
        </p>
      </div>
    );
  }

  const {
    kpis = [],
    charts = [],
    anomalies = [],
    forecasts = [],
    sentiment = null,
    executive_summary = '',
    dashboard_explanation = '',
    key_actions = [],
    data_profile = null,
    matrix_data = null,
    slicer_dimension = '',
    slicer_categories = [],
  } = dashboardData;

  const handleInvestigate = (questionText) => {
    onAskQuestion?.(questionText);
  };

  // Filter KPIs by Metric Type
  const filteredKpis = useMemo(() => {
    if (!kpis || kpis.length === 0) return [];
    if (!metricFilter || metricFilter === 'all') return kpis;
    return kpis.filter((k) => {
      const label = `${k.label || ''} ${k.category || ''} ${k.name || ''}`.toLowerCase();
      if (metricFilter === 'revenue') return /revenue|sales|income|amount|total|gmv|spend|price/.test(label);
      if (metricFilter === 'volume') return /unit|volume|count|order|quantity|user|txn|feedback/.test(label);
      if (metricFilter === 'profit') return /profit|margin|cost|roi|ebitda|gain|net/.test(label);
      return true;
    });
  }, [kpis, metricFilter]);

  // Filter matrix rows based on selected slicer category
  const filteredMatrixRows = useMemo(() => {
    const rows = matrix_data?.rows || [];
    if (!selectedCategory || !slicer_dimension) return rows;
    return rows.filter((r) => String(r[slicer_dimension]) === String(selectedCategory));
  }, [matrix_data, slicer_dimension, selectedCategory]);

  const navTabs = [
    { id: 'canvas', label: 'Executive Canvas', icon: LayoutDashboard, count: kpis.length },
    { id: 'trends', label: 'Trends & Forecasts', icon: LineChart, count: charts.length + forecasts.length },
    { id: 'diagnostics', label: 'Anomaly Diagnostics', icon: AlertTriangle, count: anomalies.length + (sentiment ? 1 : 0) },
    { id: 'matrix', label: 'Data Matrix', icon: Table, count: matrix_data?.rows?.length ?? data_profile?.rows },
    { id: 'profiling', label: 'Dataset Profile', icon: Binary, count: data_profile?.data_health_score ? `${data_profile.data_health_score}%` : null },
  ];

  return (
    <div className="flex-1 overflow-y-auto px-4 md:px-8 py-5 custom-scrollbar bg-[#f8fafc] text-slate-800">
      <div className="max-w-[1320px] w-full mx-auto flex flex-col gap-4">
        
        {/* Clean Header Bar */}
        <header className="bg-white border border-slate-200 rounded-xl px-5 py-3.5 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-slate-900 text-white flex items-center justify-center flex-shrink-0">
              <BarChart3 size={16} />
            </div>

            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-bold text-slate-900 tracking-tight">
                  Executive BI Dashboard
                </h1>
                {data_profile?.filename && (
                  <span className="text-xs text-slate-500 font-normal">
                    &bull; {data_profile.filename} ({data_profile.rows?.toLocaleString()} records)
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500">
                Data profiling &bull; KPI discovery &bull; Trend forecasting &bull; Anomaly detection
              </p>
            </div>
          </div>

          {/* Action Toolbar */}
          <div className="flex items-center gap-2 self-start sm:self-center">
            {onRefresh && (
              <button
                onClick={onRefresh}
                title="Refresh dashboard data"
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-700 hover:text-slate-900 bg-slate-100 hover:bg-slate-200/80 border border-slate-200 transition-all cursor-pointer shadow-xs"
              >
                <RefreshCw size={13} />
                <span className="hidden md:inline">Refresh</span>
              </button>
            )}

            <button
              onClick={() => onAskQuestion?.('Provide an executive breakdown of these metrics with strategic growth levers.')}
              className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white transition-all cursor-pointer shadow-xs"
            >
              <MessageSquare size={13} />
              <span>Ask Analyst</span>
            </button>
          </div>
        </header>

        {/* Tab Navigation */}
        <div className="flex items-center border-b border-slate-200 overflow-x-auto gap-1 px-1 select-none">
          {navTabs.map((tab) => {
            const Icon = tab.icon;
            const active = activePage === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActivePage(tab.id)}
                className={`flex items-center gap-2 px-3.5 py-2 text-xs font-medium rounded-t-lg transition-all border-b-2 cursor-pointer whitespace-nowrap ${
                  active
                    ? 'border-slate-900 text-slate-900 bg-white font-bold'
                    : 'border-transparent text-slate-500 hover:text-slate-800 hover:bg-slate-100/50'
                }`}
              >
                <Icon size={14} className={active ? 'text-slate-900' : 'text-slate-400'} />
                <span>{tab.label}</span>
                {tab.count !== undefined && tab.count !== null && (
                  <span
                    className={`text-[10.5px] px-1.5 py-0.2 rounded-full font-semibold ${
                      active
                        ? 'bg-slate-100 text-slate-900'
                        : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Interactive Slicer Ribbon */}
        <SlicerRibbon
          categories={slicer_categories}
          selectedCategory={selectedCategory}
          onSelectCategory={setSelectedCategory}
          metricFilter={metricFilter}
          onSelectMetricFilter={setMetricFilter}
          totalCount={matrix_data?.total_rows ?? data_profile?.rows ?? 0}
          filteredCount={selectedCategory ? filteredMatrixRows.length : (matrix_data?.total_rows ?? data_profile?.rows ?? 0)}
        />

        {/* Page 1: Executive Canvas */}
        {activePage === 'canvas' && (
          <div className="flex flex-col gap-5">
            {/* Executive Summary */}
            {(executive_summary || (key_actions && key_actions.length > 0)) && (
              <SmartNarrative
                summary={executive_summary}
                keyActions={key_actions}
                onInvestigate={handleInvestigate}
              />
            )}

            {/* KPI Cards */}
            {filteredKpis && filteredKpis.length > 0 && (
              <section className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between px-1">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                    Discovered Key Performance Indicators ({filteredKpis.length})
                  </h2>
                  <span className="text-[11px] text-slate-500 font-medium">
                    Ranked by business variance
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  {filteredKpis.map((kpi, idx) => (
                    <KpiCard
                      key={idx}
                      {...kpi}
                      index={idx}
                      onInvestigate={handleInvestigate}
                    />
                  ))}
                </div>
              </section>
            )}

            {/* Core Visuals */}
            {charts && charts.length > 0 && (
              <section className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between px-1">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                    Key Visualizations ({charts.length})
                  </h2>
                  <button
                    onClick={() => setActivePage('trends')}
                    className="text-xs font-medium text-slate-600 hover:text-slate-900 flex items-center gap-0.5 cursor-pointer"
                  >
                    <span>View all forecasts & trends</span>
                    <ChevronRight size={13} />
                  </button>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {charts.slice(0, 2).map((chart, idx) => (
                    <TrendChart
                      key={idx}
                      title={chart.title}
                      figure={chart.data}
                      category={chart.category || 'trend'}
                      index={idx}
                      onInvestigate={handleInvestigate}
                    />
                  ))}
                </div>
              </section>
            )}

            {/* Clean Anomaly Callout */}
            {anomalies && anomalies.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
                <div className="flex items-start sm:items-center gap-3">
                  <div className="w-7 h-7 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center flex-shrink-0">
                    <AlertTriangle size={15} />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900">
                      {anomalies.length} Statistical Outliers Isolated
                    </h4>
                    <p className="text-xs text-slate-500">
                      Significant deviation observed in {anomalies.map((a) => a.column).join(', ')}.
                    </p>
                  </div>
                </div>

                <button
                  onClick={() => setActivePage('diagnostics')}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-800 transition-colors cursor-pointer self-start sm:self-center"
                >
                  Review Outliers
                </button>
              </div>
            )}
          </div>
        )}

        {/* Page 2: Trends & Forecasts */}
        {activePage === 'trends' && (
          <div className="flex flex-col gap-6">
            {forecasts && forecasts.length > 0 && (
              <section className="flex flex-col gap-3">
                <div className="flex items-center justify-between px-1">
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                      Predictive Projections ({forecasts.length})
                    </h2>
                    <p className="text-xs text-slate-500">
                      Forward linear regression trendlines with variance horizon
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {forecasts.map((forecast, idx) => (
                    <ForecastChart
                      key={idx}
                      title={forecast.title}
                      figure={forecast.data}
                      index={idx}
                      onInvestigate={handleInvestigate}
                    />
                  ))}
                </div>
              </section>
            )}

            {charts && charts.length > 0 && (
              <section className="flex flex-col gap-3">
                <div className="flex items-center justify-between px-1">
                  <div>
                    <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                      Historical Trends & Distributions ({charts.length})
                    </h2>
                    <p className="text-xs text-slate-500">
                      Visual summaries with in-chart table projection
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {charts.map((chart, idx) => (
                    <TrendChart
                      key={idx}
                      title={chart.title}
                      figure={chart.data}
                      category={chart.category || 'trend'}
                      index={idx}
                      onInvestigate={handleInvestigate}
                    />
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* Page 3: Diagnostics */}
        {activePage === 'diagnostics' && (
          <div className="flex flex-col gap-5">
            <AnomalyAlert
              anomalies={anomalies}
              onInvestigate={handleInvestigate}
            />

            {sentiment && (
              <SentimentGauge
                sentiment={sentiment}
                onInvestigate={handleInvestigate}
              />
            )}
          </div>
        )}

        {/* Page 4: Data Matrix */}
        {activePage === 'matrix' && (
          <div className="flex flex-col gap-4">
            {matrix_data && matrix_data.columns && matrix_data.rows ? (
              <DataMatrixView
                columns={matrix_data.columns}
                rows={filteredMatrixRows}
              />
            ) : (
              <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-500">
                <Table size={24} className="mx-auto mb-2 text-slate-400" />
                <p className="text-xs">No records available for matrix view.</p>
              </div>
            )}
          </div>
        )}

        {/* Page 5: Dataset Profile */}
        {activePage === 'profiling' && (
          <div className="flex flex-col gap-5">
            {data_profile && <DataProfileBadge profile={data_profile} />}

            <DashboardExplanation
              explanation={dashboard_explanation}
              dataProfile={data_profile}
            />
          </div>
        )}

        {/* Minimal Bottom Prompt */}
        <div className="mt-2 p-4 rounded-xl bg-white border border-slate-200 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h4 className="text-xs font-bold text-slate-900">
              Have specific questions about this dataset?
            </h4>
            <p className="text-xs text-slate-500">
              Ask natural language queries to compute custom cohorts, correlations, or deep-dives.
            </p>
          </div>

          <button
            onClick={() => onAskQuestion?.('')}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white transition-all cursor-pointer self-start sm:self-center"
          >
            <span>Open Conversational Chat</span>
            <ArrowRight size={13} />
          </button>
        </div>

      </div>
    </div>
  );
}
