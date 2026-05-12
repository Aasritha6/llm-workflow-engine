import axios from 'axios'
import type { AgentResponse, WorkflowResult, SystemStats, RAGResult } from '../types'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 120000,
})

export const agentApi = {
  research: async (task: string, context = '', llmProvider = 'mock'): Promise<AgentResponse> => {
    const { data } = await api.post('/api/agents/research', { task, context, llm_provider: llmProvider })
    return data
  },

  write: async (task: string, context = '', llmProvider = 'mock'): Promise<AgentResponse> => {
    const { data } = await api.post('/api/agents/write', { task, context, llm_provider: llmProvider })
    return data
  },

  code: async (task: string, language = 'python', requirements = ''): Promise<AgentResponse> => {
    const { data } = await api.post('/api/agents/code', { task, language, requirements })
    return data
  },

  qa: async (content: string, contentType = 'general'): Promise<AgentResponse> => {
    const { data } = await api.post('/api/agents/qa', { content, content_type: contentType })
    return data
  },
}

export const workflowApi = {
  execute: async (workflowType: string, topic: string, llmProvider = 'mock'): Promise<WorkflowResult> => {
    const { data } = await api.post('/api/workflows/execute', {
      workflow_type: workflowType,
      topic,
      llm_provider: llmProvider
    })
    return data
  },
}

export const ragApi = {
  query: async (query: string, topK = 5): Promise<RAGResult> => {
    const { data } = await api.post('/api/rag/query', { query, top_k: topK })
    return data
  },

  ingest: async (text: string, source = 'web_upload') => {
    const { data } = await api.post('/api/rag/ingest', { text, source })
    return data
  },
}

export const statsApi = {
  getStats: async (): Promise<SystemStats> => {
    const { data } = await api.get('/api/stats')
    return data
  },

  getHealth: async () => {
    const { data } = await api.get('/api/health')
    return data
  },

  getLogs: async (agent?: string, limit = 50) => {
    const { data } = await api.get('/api/logs', { params: { agent, limit } })
    return data
  },
}

export default api
