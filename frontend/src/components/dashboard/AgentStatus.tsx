import { motion } from 'framer-motion'
import { Brain, MessageSquare, Code, ShieldCheck, Activity, Loader2 } from 'lucide-react'
import type { SystemStats } from '../../types'

const agents = [
  { key: 'research', name: 'Research Analyst', icon: Brain, color: 'emerald', desc: 'Multi-source research & analysis' },
  { key: 'writing', name: 'Technical Writer', icon: MessageSquare, color: 'amber', desc: 'Content creation & documentation' },
  { key: 'coding', name: 'Software Engineer', icon: Code, color: 'violet', desc: 'Code generation & review' },
  { key: 'qa', name: 'QA Specialist', icon: ShieldCheck, color: 'rose', desc: 'Quality assurance & review' },
]

const colorClasses: Record<string, { bg: string; text: string; bar: string; border: string }> = {
  emerald: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', bar: 'bg-emerald-500', border: 'border-emerald-500/20' },
  amber: { bg: 'bg-amber-500/10', text: 'text-amber-400', bar: 'bg-amber-500', border: 'border-amber-500/20' },
  violet: { bg: 'bg-violet-500/10', text: 'text-violet-400', bar: 'bg-violet-500', border: 'border-violet-500/20' },
  rose: { bg: 'bg-rose-500/10', text: 'text-rose-400', bar: 'bg-rose-500', border: 'border-rose-500/20' },
}

interface AgentStatusProps {
  stats: SystemStats | null
  loading: boolean
}

export default function AgentStatus({ stats, loading }: AgentStatusProps) {
  return (
    <div className="glass-panel p-6">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-artify-500/20 flex items-center justify-center">
            <Activity className="w-5 h-5 text-artify-400" />
          </div>
          <div>
            <h3 className="font-semibold text-lg">Agent Status</h3>
            <p className="text-sm text-gray-400">Real-time performance metrics</p>
          </div>
        </div>
        {loading && <Loader2 className="w-5 h-5 animate-spin text-gray-500" />}
      </div>

      <div className="space-y-4">
        {agents.map((agent) => {
          const agentStats = stats?.monitor?.agents?.[agent.key]
          const colors = colorClasses[agent.color]
          const successRate = agentStats?.success_rate || 0
          const latency = agentStats?.avg_latency_ms || 0
          const calls = agentStats?.total_calls || 0

          return (
            <motion.div
              key={agent.key}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              className={`flex items-center gap-4 p-4 rounded-xl bg-dark-700/30 border ${colors.border} hover:bg-dark-700/50 transition-all duration-300`}
            >
              <div className={`w-12 h-12 rounded-xl ${colors.bg} flex items-center justify-center flex-shrink-0`}>
                <agent.icon className={`w-6 h-6 ${colors.text}`} />
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="font-semibold text-sm">{agent.name}</h4>
                  <span className={`text-xs font-medium ${colors.text}`}>{successRate}% success</span>
                </div>
                <p className="text-xs text-gray-500 mb-2">{agent.desc}</p>

                <div className="flex items-center gap-4">
                  <div className="flex-1">
                    <div className="flex justify-between text-xs text-gray-500 mb-1">
                      <span>Success Rate</span>
                      <span>{calls} calls</span>
                    </div>
                    <div className="h-2 bg-dark-600 rounded-full overflow-hidden">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: successRate + '%' }}
                        transition={{ duration: 1, ease: 'easeOut' }}
                        className={`h-full ${colors.bar} rounded-full`}
                      />
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0">
                    <p className="text-xs text-gray-500">Latency</p>
                    <p className="text-sm font-medium">{latency > 0 ? Math.round(latency) + 'ms' : '—'}</p>
                  </div>
                </div>
              </div>

              <div className="flex-shrink-0">
                <div className={`w-3 h-3 rounded-full ${colors.bar} animate-pulse`} />
              </div>
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
