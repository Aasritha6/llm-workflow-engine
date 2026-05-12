import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  Brain,
  MessageSquare,
  Code,
  ShieldCheck,
  Activity,
  Zap,
  Clock,
  Database,
  TrendingUp,
  AlertCircle
} from 'lucide-react'
import StatsCard from './StatsCard'
import AgentStatus from './AgentStatus'
import PerformanceChart from './PerformanceChart'
import RecentActivity from './RecentActivity'
import { useStats } from '../../hooks/useStats'

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 }
  }
}

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 }
}

export default function Dashboard() {
  const { stats, loading } = useStats(5000)
  const [currentTime, setCurrentTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  const statsCards = [
    {
      title: 'Research Agent',
      value: stats?.monitor?.agents?.research?.total_calls?.toString() || '0',
      subtitle: 'Total Calls',
      icon: Brain,
      color: 'emerald',
      trend: '+' + (stats?.monitor?.agents?.research?.success_rate || 0) + '% success',
      trendUp: true
    },
    {
      title: 'Writer Agent',
      value: stats?.monitor?.agents?.writing?.total_calls?.toString() || '0',
      subtitle: 'Total Calls',
      icon: MessageSquare,
      color: 'amber',
      trend: '+' + (stats?.monitor?.agents?.writing?.success_rate || 0) + '% success',
      trendUp: true
    },
    {
      title: 'Coder Agent',
      value: stats?.monitor?.agents?.coding?.total_calls?.toString() || '0',
      subtitle: 'Total Calls',
      icon: Code,
      color: 'violet',
      trend: '+' + (stats?.monitor?.agents?.coding?.success_rate || 0) + '% success',
      trendUp: true
    },
    {
      title: 'QA Agent',
      value: stats?.monitor?.agents?.qa?.total_calls?.toString() || '0',
      subtitle: 'Total Calls',
      icon: ShieldCheck,
      color: 'rose',
      trend: '+' + (stats?.monitor?.agents?.qa?.success_rate || 0) + '% success',
      trendUp: true
    },
  ]

  const systemMetrics = [
    {
      label: 'Active Workflows',
      value: stats?.crew?.active_workflows?.toString() || '0',
      icon: Activity,
      color: 'text-artify-400'
    },
    {
      label: 'Total Tokens',
      value: stats?.monitor?.llm?.total_tokens?.toLocaleString() || '0',
      icon: Zap,
      color: 'text-amber-400'
    },
    {
      label: 'Documents',
      value: stats?.rag?.total_documents?.toString() || '0',
      icon: Database,
      color: 'text-violet-400'
    },
    {
      label: 'Uptime',
      value: Math.floor((stats?.monitor?.uptime_seconds || 0) / 60) + 'm',
      icon: Clock,
      color: 'text-emerald-400'
    },
  ]

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Header */}
      <motion.div variants={itemVariants} className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold gradient-text">Dashboard</h1>
          <p className="text-gray-400 mt-1">
            {currentTime.toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
            {' · '}
            {currentTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-4 py-2 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
            <div className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
            <span className="text-sm text-emerald-400 font-medium">All Systems Operational</span>
          </div>
        </div>
      </motion.div>

      {/* Stats Grid */}
      <motion.div variants={itemVariants} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statsCards.map((card, i) => (
          <StatsCard key={i} {...card} loading={loading} />
        ))}
      </motion.div>

      {/* System Metrics Bar */}
      <motion.div variants={itemVariants} className="glass-panel p-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {systemMetrics.map((metric, i) => (
            <div key={i} className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl bg-dark-700 flex items-center justify-center ${metric.color}`}>
                <metric.icon className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs text-gray-500">{metric.label}</p>
                <p className="text-lg font-bold text-white">{metric.value}</p>
              </div>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Agent Status */}
        <motion.div variants={itemVariants} className="lg:col-span-2">
          <AgentStatus stats={stats} loading={loading} />
        </motion.div>

        {/* Recent Activity */}
        <motion.div variants={itemVariants}>
          <RecentActivity />
        </motion.div>
      </div>

      {/* Performance Chart */}
      <motion.div variants={itemVariants}>
        <PerformanceChart />
      </motion.div>

      {/* Quick Actions */}
      <motion.div variants={itemVariants} className="glass-panel p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-artify-400" />
          Quick Actions
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[
            { label: 'New Research', desc: 'Start a research task', color: 'from-emerald-500/20 to-emerald-600/10', border: 'border-emerald-500/20', text: 'text-emerald-400' },
            { label: 'Write Content', desc: 'Generate documentation', color: 'from-amber-500/20 to-amber-600/10', border: 'border-amber-500/20', text: 'text-amber-400' },
            { label: 'Generate Code', desc: 'Create Python functions', color: 'from-violet-500/20 to-violet-600/10', border: 'border-violet-500/20', text: 'text-violet-400' },
            { label: 'Run Workflow', desc: 'Multi-agent pipeline', color: 'from-artify-500/20 to-artify-600/10', border: 'border-artify-500/20', text: 'text-artify-400' },
          ].map((action, i) => (
            <motion.button
              key={i}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className={`p-4 rounded-xl bg-gradient-to-br ${action.color} border ${action.border} text-left transition-all duration-300 hover:shadow-lg`}
            >
              <p className={`font-semibold ${action.text}`}>{action.label}</p>
              <p className="text-xs text-gray-400 mt-1">{action.desc}</p>
            </motion.button>
          ))}
        </div>
      </motion.div>
    </motion.div>
  )
}
