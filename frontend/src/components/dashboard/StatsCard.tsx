import { motion } from 'framer-motion'
import { Loader2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

interface StatsCardProps {
  title: string
  value: string
  subtitle: string
  icon: React.ComponentType<any>
  color: string
  trend: string
  trendUp: boolean
  loading?: boolean
}

const colorMap: Record<string, { bg: string; text: string; border: string; glow: string }> = {
  emerald: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20', glow: 'shadow-emerald-500/10' },
  amber: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20', glow: 'shadow-amber-500/10' },
  violet: { bg: 'bg-violet-500/10', text: 'text-violet-400', border: 'border-violet-500/20', glow: 'shadow-violet-500/10' },
  rose: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20', glow: 'shadow-rose-500/10' },
  artify: { bg: 'bg-artify-500/10', text: 'text-artify-400', border: 'border-artify-500/20', glow: 'shadow-artify-500/10' },
}

export default function StatsCard({ title, value, subtitle, icon: Icon, color, trend, trendUp, loading }: StatsCardProps) {
  const colors = colorMap[color] || colorMap.artify

  return (
    <motion.div
      whileHover={{ y: -4 }}
      className={`glass-card p-5 border ${colors.border} hover:shadow-lg ${colors.glow} transition-all duration-300`}
    >
      <div className="flex items-start justify-between">
        <div className={`w-10 h-10 rounded-xl ${colors.bg} flex items-center justify-center`}>
          <Icon className={`w-5 h-5 ${colors.text}`} />
        </div>
        <div className={`flex items-center gap-1 text-xs font-medium ${trendUp ? 'text-emerald-400' : 'text-rose-400'}`}>
          <span>{trend}</span>
        </div>
      </div>
      <div className="mt-4">
        {loading ? (
          <Loader2 className="w-6 h-6 animate-spin text-gray-500" />
        ) : (
          <>
            <p className="text-2xl font-bold text-white">{value}</p>
            <p className="text-sm text-gray-400 mt-1">{subtitle}</p>
          </>
        )}
      </div>
      <p className="text-xs text-gray-500 mt-3 font-medium">{title}</p>
    </motion.div>
  )
}
