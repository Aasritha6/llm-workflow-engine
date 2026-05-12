import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  LayoutDashboard,
  MessageSquare,
  GitBranch,
  Database,
  Settings as SettingsIcon,
  Menu,
  X,
  Cpu,
  Zap,
  Activity
} from 'lucide-react'
import { cn } from '../utils/cn'

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/chat', label: 'Agent Chat', icon: MessageSquare },
  { path: '/workflows', label: 'Workflows', icon: GitBranch },
  { path: '/rag', label: 'Knowledge Base', icon: Database },
  { path: '/settings', label: 'Settings', icon: SettingsIcon },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const location = useLocation()

  return (
    <div className="flex h-screen bg-dark-900 overflow-hidden">
      {/* Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.aside
            initial={{ x: -280 }}
            animate={{ x: 0 }}
            exit={{ x: -280 }}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            className="fixed lg:relative z-50 w-[280px] h-full bg-dark-800/90 backdrop-blur-xl border-r border-white/5 flex flex-col"
          >
            {/* Logo */}
            <div className="p-6 border-b border-white/5">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-artify-500 to-artify-700 flex items-center justify-center shadow-lg shadow-artify-500/20">
                  <Cpu className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h1 className="font-bold text-lg tracking-tight">Artify AI</h1>
                  <p className="text-xs text-gray-400">Agent Platform v1.0</p>
                </div>
              </div>
            </div>

            {/* Status Badge */}
            <div className="px-4 py-3">
              <div className="flex items-center gap-2 px-3 py-2 bg-emerald-500/10 border border-emerald-500/20 rounded-lg">
                <div className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
                <span className="text-xs text-emerald-400 font-medium">System Online</span>
                <Zap className="w-3 h-3 text-emerald-400 ml-auto" />
              </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 px-3 py-4 space-y-1">
              {navItems.map((item) => {
                const isActive = location.pathname === item.path
                const Icon = item.icon
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    className={cn(
                      'flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 group',
                      isActive
                        ? 'bg-artify-500/15 text-artify-400 border border-artify-500/20'
                        : 'text-gray-400 hover:bg-white/5 hover:text-white'
                    )}
                  >
                    <Icon className={cn('w-5 h-5', isActive && 'text-artify-400')} />
                    <span className="font-medium text-sm">{item.label}</span>
                    {isActive && (
                      <motion.div
                        layoutId="activeIndicator"
                        className="ml-auto w-1.5 h-1.5 bg-artify-400 rounded-full"
                      />
                    )}
                  </Link>
                )
              })}
            </nav>

            {/* Footer Stats */}
            <div className="p-4 border-t border-white/5">
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs text-gray-500">
                  <span className="flex items-center gap-1.5">
                    <Activity className="w-3 h-3" />
                    Latency
                  </span>
                  <span className="text-emerald-400">~450ms</span>
                </div>
                <div className="flex items-center justify-between text-xs text-gray-500">
                  <span>Cost</span>
                  <span className="text-artify-400">$0.00</span>
                </div>
              </div>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-16 border-b border-white/5 flex items-center px-6 bg-dark-900/80 backdrop-blur-xl">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 rounded-lg hover:bg-white/5 transition-colors"
          >
            {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <div className="ml-4 flex items-center gap-2">
            <span className="text-sm text-gray-400">/</span>
            <span className="text-sm font-medium">
              {navItems.find((n) => n.path === location.pathname)?.label || 'Dashboard'}
            </span>
          </div>
          <div className="ml-auto flex items-center gap-4">
            <div className="flex items-center gap-2 px-3 py-1.5 bg-dark-700/50 rounded-lg border border-white/5">
              <div className="w-2 h-2 bg-emerald-400 rounded-full" />
              <span className="text-xs text-gray-300">Mock Mode</span>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-auto p-6">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="max-w-7xl mx-auto"
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  )
}
