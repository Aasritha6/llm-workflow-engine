export interface AgentResponse {
  content: string;
  metadata: Record<string, any>;
  latency_ms: number;
  tokens_used: number;
  cost_usd: number;
  success: boolean;
  error: string | null;
}

export interface WorkflowTask {
  id: string;
  description: string;
  agent_type: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'reviewing';
  dependencies: string[];
  result?: AgentResponse;
  error?: string;
}

export interface WorkflowResult {
  workflow_id: string;
  tasks: WorkflowTask[];
  final_output: string;
  execution_time_ms: number;
  success: boolean;
  metrics: {
    total_tasks: number;
    completed: number;
    failed: number;
    execution_time_ms: number;
    total_tokens: number;
    total_cost: number;
  };
}

export interface SystemStats {
  monitor: {
    uptime_seconds: number;
    total_tasks: number;
    agents: Record<string, {
      avg_latency_ms: number;
      total_calls: number;
      success_rate: number;
      error_rate: number;
    }>;
    system?: {
      avg_memory_mb: number;
      max_memory_mb: number;
    };
    llm?: {
      total_tokens: number;
      total_cost_usd: number;
    };
  };
  crew: {
    active_workflows: number;
  };
  database: Record<string, number>;
  rag: {
    total_documents: number;
    dimension: number;
  };
}

export interface RAGResult {
  answer_context: string;
  sources: Array<{
    source: string;
    score: number;
    doc_id: string;
  }>;
  confidence: number;
  retrieved_chunks: number;
  query: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent?: string;
  timestamp: string;
  metadata?: Record<string, any>;
}

export type AgentType = 'research' | 'writer' | 'coder' | 'qa';
export type WorkflowType = 'research_report' | 'code_project' | 'content_creation' | 'full_stack';
