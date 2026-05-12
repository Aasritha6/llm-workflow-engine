import { useState } from 'react'
import { motion } from 'framer-motion'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts'
import { TrendingUp, BarChart3, Activity } from 'lucide-react'

const mockData = [
  { name: 'Research', latency: 450, tokens: 1200, calls: 45 },
  { name: 'Writer', latency: 380, tokens: 980, calls: 32 },
  { name: 'Coder', latency: 520, tokens: 1500, calls: 28 },
  { name: 'QA', latency: 290, tokens: 650, calls: 38 },
]

const timeSeriesData = [
  { time: '00:00', requests: 12, errors: 0 },
  { time: '04:00', requests: 8, errors: 1 },
  { time: '08:00', requests: 25, errors: 0 },
  { time: '12:00', requests: 42, errors: 2 },
  { time: '16:00', requests: 35, errors: 1 },
  { time: '20:00', requests: 18, errors: 0 },
]

type ChartType = 'latency' | 'tokens' | 'requests'

export default function PerformanceChart() {
  const [chartType, setChartType] = useState<ChartType>('latency')

  const chartTypes: { key: ChartType; label: string; icon: typeof TrendingUp }[] = [
    { key: 'latency', label: 'Latency', icon: Activity },
    { key: 'tokens', label: 'Token Usage', icon: BarChart3 },
    { key: 'requests', label: 'Requests', icon: TrendingUp },
  ]

  return (
    <div className="glass-panel p-6">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-artify-500/20 flex items-center justify-center">
            <TrendingUp className="w-5 h-5 text-artify-400" />
          </div>
          <div>
            <h3 className="font-semibold text-lg">Performance Analytics</h3>
            <p className="text-sm text-gray-400">Agent performance over time</p>
          </div>
        </div>
        <div className="flex gap-2">
          {chartTypes.map((type) => {
            const Icon = type.icon
            return (
              <button
                key={type.key}
                onClick={() => setChartType(type.key)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-300 ${
                  chartType === type.key
                    ? 'bg-artify-500/20 text-artify-400 border border-artify-500/30'
                    : 'bg-dark-700/50 text-gray-400 border border-white/5 hover:bg-dark-600/50'
                }`}
              >
                <Icon className="w-4 h-4" />
                {type.label}
              </button>
            )
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Bar Chart */}
        <motion.div
          key={chartType + '-bar'}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="h-[300px]"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={mockData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252542" />
              <XAxis dataKey="name" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1a1a2e',
                  border: '1px solid #252542',
                  borderRadius: '12px',
                  color: '#fff',
                }}
              />
              <Bar
                dataKey={chartType === 'latency' ? 'latency' : chartType === 'tokens' ? 'tokens' : 'calls'}
                fill="#0ea5e9"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Area Chart */}
        <motion.div
          key={chartType + '-area'}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="h-[300px]"
        >
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={timeSeriesData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252542" />
              <XAxis dataKey="time" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1a1a2e',
                  border: '1px solid #252542',
                  borderRadius: '12px',
                  color: '#fff',
                }}
              />
              <Area
                type="monotone"
                dataKey="requests"
                stroke="#0ea5e9"
                fill="#0ea5e9"
                fillOpacity={0.2}
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="errors"
                stroke="#f43f5e"
                fill="#f43f5e"
                fillOpacity={0.1}
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>
      </div>
    </div>
  )
}
