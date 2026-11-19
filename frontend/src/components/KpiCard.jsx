import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Minus, ChevronRight } from 'lucide-react';

function PowerBiSparkline({ data, color = '#334155', width = 96, height = 30 }) {
  if (!data || data.length < 2) return null;
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const points = data
    .map((v, i) => `${(i / (data.length - 1)) * width},${height - ((v - min) / range) * (height - 6) - 3}`)
    .join(' ');

  const areaPoints = `${points} ${width},${height} 0,${height}`;
  const gradId = `spark-grad-${Math.abs(color.split('').reduce((a, b) => ((a << 5) - a) + b.charCodeAt(0), 0))}`;

  return (
    <svg width={width} height={height} className="overflow-visible flex-shrink-0">
      <defs>
        <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.15" />
          <stop offset="100%" stopColor={color} stopOpacity="0.0" />
        </linearGradient>
      </defs>
      <polygon points={areaPoints} fill={`url(#${gradId})`} />
      <polyline
        points={points}
        fill="none"
        stroke={color}
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export default function KpiCard({
  label,
  value,
  formatted,
  trend,
  change,
  sparkline,
  index = 0,
  onInvestigate,
}) {
  const isUp = trend === 'up';
  const isDown = trend === 'down';
  const trendColor = isUp ? '#0f766e' : isDown ? '#b91c1c' : '#475569';

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: index * 0.04 }}
      className="group relative bg-white border border-slate-200 border-t-2 border-t-slate-800 rounded-xl p-4 shadow-xs hover:border-slate-300 transition-all flex flex-col justify-between cursor-pointer"
      onClick={() => onInvestigate?.(`Analyze trends, drivers, and variance for the metric: ${label}`)}
    >
      {/* Top Header: Label & Trend Pill */}
      <div className="flex items-center justify-between gap-2 mb-2">
        <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 truncate" title={label}>
          {label}
        </span>

        {change && (
          <span
            className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-md ${
              isUp
                ? 'bg-emerald-50 text-emerald-800 border border-emerald-100'
                : isDown
                ? 'bg-rose-50 text-rose-800 border border-rose-100'
                : 'bg-slate-100 text-slate-700'
            }`}
          >
            {isUp && <TrendingUp size={11} strokeWidth={2} />}
            {isDown && <TrendingDown size={11} strokeWidth={2} />}
            {!isUp && !isDown && <Minus size={11} strokeWidth={2} />}
            <span>{change}</span>
          </span>
        )}
      </div>

      {/* Primary Value & Sparkline */}
      <div className="flex items-baseline justify-between gap-3 my-2">
        <div className="min-w-0">
          <p className="text-3xl font-extrabold tracking-tight text-slate-900 font-sans leading-none">
            {formatted || value}
          </p>
        </div>

        {sparkline && sparkline.length > 1 && (
          <div className="flex items-center">
            <PowerBiSparkline data={sparkline} color={trendColor} />
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="mt-2 pt-2 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-400">
        <span className="font-medium text-slate-500">
          {isUp ? 'Trending positive' : isDown ? 'Below baseline' : 'Stable'}
        </span>
        <span className="text-slate-900 font-semibold opacity-0 group-hover:opacity-100 transition-opacity flex items-center gap-0.5">
          <span>Analyze</span>
          <ChevronRight size={12} />
        </span>
      </div>
    </motion.div>
  );
}
