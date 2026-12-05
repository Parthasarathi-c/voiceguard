import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { formatDate, severityLabel } from '../lib/format'
import type { SeverityCount, TrendPoint } from '../lib/types'
import { EmptyState } from './States'

const tooltipStyle = {
  borderRadius: 12,
  border: '1px solid #e2e8f0',
  boxShadow: '0 10px 30px rgba(8,13,22,0.08)',
  fontSize: 12,
}

export function TrendChart({ data }: { data: TrendPoint[] }) {
  const hasData = data.some((point) => point.total > 0)
  if (!hasData) {
    return (
      <EmptyState
        title="No conversations in this period"
        description="Trend lines appear once transcripts are ingested."
      />
    )
  }
  return (
    <div className="h-[290px] w-full px-1 pt-2">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 0 }}>
          <defs>
            <linearGradient id="trendTotal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#64748b" stopOpacity={0.22} />
              <stop offset="100%" stopColor="#64748b" stopOpacity={0.01} />
            </linearGradient>
            <linearGradient id="trendViolations" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#f97316" stopOpacity={0.26} />
              <stop offset="100%" stopColor="#f97316" stopOpacity={0.01} />
            </linearGradient>
            <linearGradient id="trendCritical" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#e11d48" stopOpacity={0.26} />
              <stop offset="100%" stopColor="#e11d48" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
          <XAxis
            dataKey="date"
            tickFormatter={formatDate}
            tick={{ fill: '#64748b', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            minTickGap={18}
          />
          <YAxis
            allowDecimals={false}
            tick={{ fill: '#94a3b8', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={tooltipStyle}
            labelFormatter={(value) => formatDate(String(value))}
          />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: '#64748b' }} />
          <Area
            type="monotone"
            dataKey="total"
            name="Conversations"
            stroke="#64748b"
            strokeWidth={2}
            fill="url(#trendTotal)"
          />
          <Area
            type="monotone"
            dataKey="violations"
            name="Violations"
            stroke="#f97316"
            strokeWidth={2}
            fill="url(#trendViolations)"
          />
          <Area
            type="monotone"
            dataKey="critical"
            name="Critical"
            stroke="#e11d48"
            strokeWidth={2}
            fill="url(#trendCritical)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

const severityColors: Record<string, string> = {
  critical: '#e11d48',
  high: '#f97316',
  medium: '#f59e0b',
  low: '#0ea5e9',
}

export function SeverityDonut({ data }: { data: SeverityCount[] }) {
  const total = data.reduce((sum, item) => sum + item.count, 0)
  const chartData = data.filter((item) => item.count > 0)
  if (total === 0) {
    return (
      <EmptyState
        title="No findings recorded"
        description="Severity distribution appears after the first violation."
      />
    )
  }
  return (
    <div className="relative h-[230px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={chartData}
            dataKey="count"
            nameKey="severity"
            innerRadius={62}
            outerRadius={88}
            paddingAngle={3}
            strokeWidth={0}
          >
            {chartData.map((item) => (
              <Cell key={item.severity} fill={severityColors[item.severity]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number, name: string) => [
              value,
              severityLabel(name as never),
            ]}
          />
          <Legend
            verticalAlign="bottom"
            iconType="circle"
            formatter={(value) => severityLabel(value as never)}
            wrapperStyle={{ fontSize: 11, color: '#64748b' }}
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center pb-7">
        <span className="text-2xl font-bold text-slate-900">{total}</span>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          Findings
        </span>
      </div>
    </div>
  )
}
