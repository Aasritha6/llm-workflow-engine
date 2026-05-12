import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  GitBranch,
  Play,
  Loader2,
  CheckCircle2,
  XCircle,
  Clock,
  ArrowRight,
  Brain,
  MessageSquare,
  Code,
  ShieldCheck,
  FileText,
  Download,
  Sparkles
} from 'lucide-react'
import { workflowApi } from '../../services/api'
import type { WorkflowType, WorkflowResult } from '../../types'
import toast from 'react-hot-toast'

const workflowTypes: { type: WorkflowType; name: string; desc: string; steps: { agent: string; icon: typeof Brain; color: string; label: string }[] }[] = [
  {
    type: 'research_report',
    name: 'Research Report',
    desc: 'Research a topic, write a report, and QA review it',
    steps: [
      { agent: 'research', icon: Brain, color: 'emerald', label: 'Research' },
      { agent: 'writer', icon: MessageSquare, color: 'amber', label: 'Write Report' },
      { agent: 'qa', icon: ShieldCheck, color: 'rose', label: 'QA Review' },
    ],
  },
  {
    type: 'code_project',
    name: 'Code Project',
    desc: 'Research, code, review, and document a project',
    steps: [
      { agent: 'research', icon: Brain, color: 'emerald', label: 'Research' },
      { agent: 'coder', icon: Code, color: 'violet', label: 'Code' },
      { agent: 'qa', icon: ShieldCheck, color: 'rose', label: 'Code Review' },
      { agent: 'writer', icon: MessageSquare, color: 'amber', label: 'Documentation' },
    ],
  },
  {
    type: 'content_creation',
    name: 'Content Creation',
    desc: 'Research and create polished content with QA',
    steps: [
      { agent: 'research', icon: Brain, color: 'emerald', label: 'Research' },
      { agent: 'writer', icon: MessageSquare, color: 'amber', label: 'Create Content' },
      { agent: 'qa', icon: ShieldCheck, color: 'rose', label: 'Content Review' },
    ],
  },
  {
    type: 'full_stack',
    name: 'Full Stack Dev',
    desc: 'Complete development pipeline from research to docs',
    steps: [
      { agent: 'research', icon: Brain, color: 'emerald', label: 'Architecture Research' },
      { agent: 'coder', icon: Code, color: 'violet', label: 'Development' },
      { agent: 'writer', icon: MessageSquare, color: 'amber', label: 'Technical Docs' },
      { agent: 'qa', icon: ShieldCheck, color: 'rose', label: 'Final QA' },
    ],
  },
]

const statusColors: Record<string, { bg: string; text: string; border: string; icon: typeof CheckCircle2 }> = {
  completed: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20', icon: CheckCircle2 },
  failed: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20', icon: XCircle },
  in_progress: { bg: 'bg-artify-500/10', text: 'text-artify-400', border: 'border-artify-500/20', icon: Loader2 },
  pending: { bg: 'bg-dark-700', text: 'text-gray-500', border: 'border-white/5', icon: Clock },
}

export default function WorkflowBuilder() {
  const [selectedWorkflow, setSelectedWorkflow] = useState<WorkflowType>('research_report')
  const [topic, setTopic] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<WorkflowResult | null>(null)

  const handleExecute = async () => {
    if (!topic.trim()) {
      toast.error('Please enter a topic or project description')
      return
    }

    setLoading(true)
    setResult(null)

    try {
      const data = await workflowApi.execute(selectedWorkflow, topic)
      setResult(data)
      toast.success('Workflow completed successfully!')
    } catch (error) {
      toast.error('Workflow execution failed')
    } finally {
      setLoading(false)
    }
  }

  const currentWorkflow = workflowTypes.find((w) => w.type === selectedWorkflow)!

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold gradient-text">Workflow Builder</h2>
        <p className="text-gray-400 mt-1">Orchestrate multiple agents to complete complex tasks</p>
      </div>

      {/* Workflow Type Selection */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {workflowTypes.map((workflow) => (
          <motion.button
            key={workflow.type}
            whileHover={{ scale: 1.02, y: -2 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => { setSelectedWorkflow(workflow.type); setResult(null) }}
            className={`p-5 rounded-xl border text-left transition-all duration-300 ${
              selectedWorkflow === workflow.type
                ? 'bg-artify-500/10 border-artify-500/30 shadow-lg shadow-artify-500/10'
                : 'bg-dark-800/40 border-white/5 hover:bg-dark-700/40'
            }`}
          >
            <div className="flex items-center gap-2 mb-3">
              <GitBranch className={`w-5 h-5 ${selectedWorkflow === workflow.type ? 'text-artify-400' : 'text-gray-500'}`} />
              <h3 className={`font-semibold ${selectedWorkflow === workflow.type ? 'text-white' : 'text-gray-300'}`}>
                {workflow.name}
              </h3>
            </div>
            <p className="text-xs text-gray-500 leading-relaxed">{workflow.desc}</p>

            {/* Step Preview */}
            <div className="flex items-center gap-1 mt-4">
              {workflow.steps.map((step, i) => {
                const Icon = step.icon
                return (
                  <div key={i} className="flex items-center gap-1">
                    <div className={`w-6 h-6 rounded-md flex items-center justify-center ${
                      selectedWorkflow === workflow.type ? 'bg-dark-700' : 'bg-dark-800'
                    }`}>
                      <Icon className="w-3 h-3 text-gray-400" />
                    </div>
                    {i < workflow.steps.length - 1 && (
                      <ArrowRight className="w-3 h-3 text-gray-600" />
                    )}
                  </div>
                )
              })}
            </div>
          </motion.button>
        ))}
      </div>

      {/* Selected Workflow Visualizer */}
      <motion.div
        key={selectedWorkflow}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-panel p-6"
      >
        <h3 className="font-semibold mb-6 flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-artify-400" />
          {currentWorkflow.name} Pipeline
        </h3>

        <div className="flex items-center justify-center gap-4 flex-wrap">
          {currentWorkflow.steps.map((step, i) => {
            const Icon = step.icon
            const colorMap: Record<string, { bg: string; text: string; border: string }> = {
              emerald: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20' },
              amber: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20' },
              violet: { bg: 'bg-violet-500/10', text: 'text-violet-400', border: 'border-violet-500/20' },
              rose: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20' },
            }
            const colors = colorMap[step.color]

            return (
              <div key={i} className="flex items-center gap-4">
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: i * 0.1, type: 'spring' }}
                  className={`flex flex-col items-center gap-2 p-4 rounded-xl border ${colors.border} ${colors.bg}`}
                >
                  <Icon className={`w-6 h-6 ${colors.text}`} />
                  <span className={`text-xs font-medium ${colors.text}`}>{step.label}</span>
                  <span className="text-[10px] text-gray-500 capitalize">{step.agent} Agent</span>
                </motion.div>
                {i < currentWorkflow.steps.length - 1 && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: i * 0.1 + 0.05 }}
                  >
                    <ArrowRight className="w-5 h-5 text-gray-600" />
                  </motion.div>
                )}
              </div>
            )
          })}
        </div>
      </motion.div>

      {/* Input & Execute */}
      <div className="glass-panel p-6">
        <label className="block text-sm font-medium text-gray-300 mb-3">
          Topic or Project Description
        </label>
        <div className="flex gap-3">
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder={`e.g., "AI in Healthcare" or "Build a REST API client"`}
            className="input-field flex-1"
            onKeyDown={(e) => e.key === 'Enter' && handleExecute()}
          />
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleExecute}
            disabled={loading || !topic.trim()}
            className="btn-primary flex items-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Running...
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                Execute Workflow
              </>
            )}
          </motion.button>
        </div>
      </div>

      {/* Results */}
      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="space-y-4"
          >
            {/* Metrics */}
            <div className="glass-panel p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                  Workflow Results
                </h3>
                <div className="flex items-center gap-4">
                  <span className="text-sm text-gray-400">
                    {result.metrics.completed}/{result.metrics.total_tasks} tasks completed
                  </span>
                  <span className="text-sm text-artify-400">
                    {Math.round(result.execution_time_ms)}ms
                  </span>
                </div>
              </div>

              {/* Task Status */}
              <div className="space-y-3">
                {result.tasks.map((task) => {
                  const status = statusColors[task.status] || statusColors.pending
                  const StatusIcon = status.icon

                  return (
                    <div
                      key={task.id}
                      className={`flex items-center gap-4 p-4 rounded-xl border ${status.bg} ${status.border}`}
                    >
                      <StatusIcon className={`w-5 h-5 ${status.text} ${task.status === 'in_progress' ? 'animate-spin' : ''}`} />
                      <div className="flex-1">
                        <p className="text-sm font-medium text-white">{task.description}</p>
                        <p className="text-xs text-gray-500 capitalize">{task.agent_type} Agent · {task.status}</p>
                      </div>
                      {task.status === 'completed' && (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      )}
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Output */}
            <div className="glass-panel p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <FileText className="w-5 h-5 text-artify-400" />
                  Final Output
                </h3>
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(result.final_output)
                    toast.success('Output copied!')
                  }}
                  className="btn-secondary text-sm py-2 px-4 flex items-center gap-2"
                >
                  <Download className="w-4 h-4" />
                  Copy Output
                </button>
              </div>
              <div className="bg-dark-900/50 rounded-xl p-4 border border-white/5 max-h-[500px] overflow-y-auto">
                <pre className="text-sm text-gray-300 whitespace-pre-wrap font-mono leading-relaxed">
                  {result.final_output}
                </pre>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
