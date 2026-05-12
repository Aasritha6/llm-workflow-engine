import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import {
  Send,
  Brain,
  MessageSquare,
  Code,
  ShieldCheck,
  Loader2,
  Copy,
  Check,
  Sparkles,
  User,
  Bot,
  Trash2,
  Download
} from 'lucide-react'
import { agentApi } from '../../services/api'
import type { AgentType, ChatMessage } from '../../types'
import toast from 'react-hot-toast'

const agents: { type: AgentType; name: string; icon: typeof Brain; color: string; desc: string }[] = [
  { type: 'research', name: 'Research Analyst', icon: Brain, color: 'emerald', desc: 'Research topics & gather insights' },
  { type: 'writer', name: 'Technical Writer', icon: MessageSquare, color: 'amber', desc: 'Write content & documentation' },
  { type: 'coder', name: 'Software Engineer', icon: Code, color: 'violet', desc: 'Generate & review code' },
  { type: 'qa', name: 'QA Specialist', icon: ShieldCheck, color: 'rose', desc: 'Review quality & accuracy' },
]

const colorClasses: Record<string, { bg: string; text: string; border: string; badge: string }> = {
  emerald: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20', badge: 'agent-badge-research' },
  amber: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20', badge: 'agent-badge-writer' },
  violet: { bg: 'bg-violet-500/10', text: 'text-violet-400', border: 'border-violet-500/20', badge: 'agent-badge-coder' },
  rose: { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20', badge: 'agent-badge-qa' },
}

export default function AgentChat() {
  const [selectedAgent, setSelectedAgent] = useState<AgentType>('research')
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      role: 'system',
      content: 'Welcome to Artify AI Agent Platform! Select an agent and start collaborating.',
      timestamp: new Date().toISOString(),
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      let response
      switch (selectedAgent) {
        case 'research':
          response = await agentApi.research(input)
          break
        case 'writer':
          response = await agentApi.write(input)
          break
        case 'coder':
          response = await agentApi.code(input)
          break
        case 'qa':
          response = await agentApi.qa(input)
          break
        default:
          response = await agentApi.research(input)
      }

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.content,
        timestamp: new Date().toISOString(),
        agent: selectedAgent,
        metadata: {
          latency: response.latency_ms,
          tokens: response.tokens_used,
          success: response.success,
        },
      }

      setMessages((prev) => [...prev, assistantMessage])
    } catch (error) {
      toast.error('Failed to get response from agent')
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your request. Please try again.',
        timestamp: new Date().toISOString(),
        agent: selectedAgent,
      }
      setMessages((prev) => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = async (content: string, id: string) => {
    await navigator.clipboard.writeText(content)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 2000)
    toast.success('Copied to clipboard!')
  }

  const handleClear = () => {
    setMessages([
      {
        id: 'welcome',
        role: 'system',
        content: 'Chat cleared. Select an agent and start collaborating.',
        timestamp: new Date().toISOString(),
      }
    ])
    toast.success('Chat cleared')
  }

  const currentAgent = agents.find((a) => a.type === selectedAgent)!
  const colors = colorClasses[currentAgent.color]

  return (
    <div className="flex h-[calc(100vh-140px)] gap-6">
      {/* Agent Selector Sidebar */}
      <div className="w-72 flex-shrink-0 space-y-4">
        <div>
          <h2 className="text-2xl font-bold gradient-text">Agent Chat</h2>
          <p className="text-gray-400 mt-1 text-sm">Select an agent to collaborate with</p>
        </div>

        <div className="space-y-2">
          {agents.map((agent) => {
            const isSelected = selectedAgent === agent.type
            const agentColors = colorClasses[agent.color]
            const Icon = agent.icon

            return (
              <motion.button
                key={agent.type}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setSelectedAgent(agent.type)}
                className={`w-full flex items-center gap-3 p-4 rounded-xl border transition-all duration-300 text-left ${
                  isSelected
                    ? `${agentColors.bg} ${agentColors.border} shadow-lg`
                    : 'bg-dark-800/40 border-white/5 hover:bg-dark-700/40'
                }`}
              >
                <div className={`w-10 h-10 rounded-xl ${isSelected ? agentColors.bg : 'bg-dark-700'} flex items-center justify-center`}>
                  <Icon className={`w-5 h-5 ${isSelected ? agentColors.text : 'text-gray-400'}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className={`font-semibold text-sm ${isSelected ? 'text-white' : 'text-gray-300'}`}>
                    {agent.name}
                  </p>
                  <p className="text-xs text-gray-500 truncate">{agent.desc}</p>
                </div>
                {isSelected && (
                  <motion.div
                    layoutId="selectedAgent"
                    className={`w-2 h-2 rounded-full ${agentColors.text.replace('text-', 'bg-')}`}
                  />
                )}
              </motion.button>
            )
          })}
        </div>

        {/* Agent Info Card */}
        <div className={`glass-card p-4 border ${colors.border}`}>
          <div className="flex items-center gap-2 mb-3">
            <currentAgent.icon className={`w-4 h-4 ${colors.text}`} />
            <span className={`text-sm font-medium ${colors.text}`}>{currentAgent.name}</span>
          </div>
          <p className="text-xs text-gray-400 leading-relaxed">
            Currently active. This agent will process your requests using the selected LLM provider.
            Responses include metadata like latency and token usage.
          </p>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col glass-panel overflow-hidden">
        {/* Chat Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className={`w-8 h-8 rounded-lg ${colors.bg} flex items-center justify-center`}>
              <currentAgent.icon className={`w-4 h-4 ${colors.text}`} />
            </div>
            <div>
              <h3 className="font-semibold text-sm">{currentAgent.name}</h3>
              <p className="text-xs text-gray-500">Ready to assist</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleClear}
              className="p-2 rounded-lg hover:bg-white/5 text-gray-400 hover:text-white transition-colors"
              title="Clear chat"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          <AnimatePresence>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className={`flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
              >
                {/* Avatar */}
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
                  message.role === 'user'
                    ? 'bg-artify-500/20'
                    : message.role === 'system'
                    ? 'bg-dark-700'
                    : colors.bg
                }`}>
                  {message.role === 'user' ? (
                    <User className="w-4 h-4 text-artify-400" />
                  ) : message.role === 'system' ? (
                    <Sparkles className="w-4 h-4 text-gray-400" />
                  ) : (
                    <Bot className={`w-4 h-4 ${colors.text}`} />
                  )}
                </div>

                {/* Message Content */}
                <div className={`flex-1 max-w-[80%] ${message.role === 'user' ? 'items-end' : ''}`}>
                  <div className={`p-4 rounded-2xl ${
                    message.role === 'user'
                      ? 'bg-artify-500/15 border border-artify-500/20 ml-auto'
                      : message.role === 'system'
                      ? 'bg-dark-700/50 border border-white/5'
                      : 'bg-dark-700/30 border border-white/5'
                  }`}>
                    {message.role === 'assistant' ? (
                      <div className="prose prose-invert prose-sm max-w-none">
                        <ReactMarkdown
                          components={{
                            code({ node, inline, className, children, ...props }: any) {
                              const match = /language-(\\w+)/.exec(className || '')
                              return !inline && match ? (
                                <SyntaxHighlighter
                                  style={vscDarkPlus}
                                  language={match[1]}
                                  PreTag="div"
                                  {...props}
                                >
                                  {String(children).replace(/\n$/, '')}
                                </SyntaxHighlighter>
                              ) : (
                                <code className={className} {...props}>
                                  {children}
                                </code>
                              )
                            }
                          }}
                        >
                          {message.content}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <p className="text-sm text-gray-200">{message.content}</p>
                    )}
                  </div>

                  {/* Message Footer */}
                  <div className={`flex items-center gap-2 mt-2 ${message.role === 'user' ? 'justify-end' : ''}`}>
                    {message.metadata && (
                      <span className="text-xs text-gray-600">
                        {message.metadata.latency ? Math.round(message.metadata.latency) + 'ms · ' : ''}
                        {message.metadata.tokens ? message.metadata.tokens + ' tokens' : ''}
                      </span>
                    )}
                    {message.role === 'assistant' && (
                      <button
                        onClick={() => handleCopy(message.content, message.id)}
                        className="p-1 rounded hover:bg-white/5 text-gray-500 hover:text-white transition-colors"
                      >
                        {copiedId === message.id ? (
                          <Check className="w-3 h-3 text-emerald-400" />
                        ) : (
                          <Copy className="w-3 h-3" />
                        )}
                      </button>
                    )}
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {loading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center gap-3"
            >
              <div className={`w-8 h-8 rounded-lg ${colors.bg} flex items-center justify-center`}>
                <currentAgent.icon className={`w-4 h-4 ${colors.text}`} />
              </div>
              <div className="flex items-center gap-2 px-4 py-3 bg-dark-700/30 border border-white/5 rounded-2xl">
                <Loader2 className="w-4 h-4 animate-spin text-artify-400" />
                <span className="text-sm text-gray-400">{currentAgent.name} is thinking...</span>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="px-6 py-4 border-t border-white/5">
          <div className="flex items-end gap-3">
            <div className="flex-1 relative">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    handleSend()
                  }
                }}
                placeholder={`Ask ${currentAgent.name}...`}
                className="input-field resize-none min-h-[52px] max-h-[200px] pr-12"
                rows={1}
                style={{ height: 'auto' }}
              />
            </div>
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={handleSend}
              disabled={!input.trim() || loading}
              className="btn-primary p-3 rounded-xl"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Send className="w-5 h-5" />
              )}
            </motion.button>
          </div>
          <p className="text-xs text-gray-600 mt-2">Press Enter to send, Shift+Enter for new line</p>
        </div>
      </div>
    </div>
  )
}
