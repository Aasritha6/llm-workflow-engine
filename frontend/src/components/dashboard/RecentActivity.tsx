import { motion } from 'framer-motion'
import { Clock, Brain, MessageSquare, Code, ShieldCheck, GitBranch } from 'lucide-react'

const activities = [
  { agent: 'Research', action: 'Completed research on AI trends', time: '2 min ago', icon: Brain, color: 'emerald' },
  { agent: 'Writer', action: 'Generated technical documentation', time: '5 min ago', icon: MessageSquare, color: 'amber' },
  { agent: 'Coder', action: 'Created REST API client', time: '12 min ago', icon: Code, color: 'violet' },
  { agent: 'QA', action: 'Reviewed code quality', time: '15 min ago', icon: ShieldCheck, color: 'rose' },
  { agent: 'Workflow', action: 'Research report completed', time: '20 min ago', icon: GitBranch, color: 'artify' },
]

const colorMap: Record<string, string> = {
  emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
  violet: 'bg-violet-500/10 text-violet-400 border-violet-500/20',
  rose: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
  artify: 'bg-artify-500/10 text-artify-400 border-artify-500/20',
}

export default function RecentActivity() {
  return (
    <div className="glass-panel p-6">
      <div className="flex items-center gap-3 mb-6">
        <div className="w-10 h-10 rounded-xl bg-dark-700 flex items-center justify-center">
          <Clock className="w-5 h-5 text-gray-400" />
        </div>
        <div>
          <h3 className="font-semibold text-lg">Recent Activity</h3>
          <p className="text-sm text-gray-400">Latest agent operations</p>
        </div>
      </div>

      <div className="space-y-3">
        {activities.map((activity, i) => {
          const Icon = activity.icon
          return (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className="flex items-start gap-3 p-3 rounded-xl hover:bg-white/5 transition-colors cursor-pointer group"
            >
              <div className={`w-8 h-8 rounded-lg ${colorMap[activity.color]} flex items-center justify-center flex-shrink-0 border`}>
                <Icon className="w-4 h-4" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white group-hover:text-artify-400 transition-colors">
                  {activity.action}
                </p>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-xs text-gray-500">{activity.agent}</span>
                  <span className="text-xs text-gray-600">·</span>
                  <span className="text-xs text-gray-500">{activity.time}</span>
                </div>
              </div>
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
