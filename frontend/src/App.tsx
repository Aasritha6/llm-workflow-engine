import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './components/dashboard/Dashboard'
import AgentChat from './components/chat/AgentChat'
import WorkflowBuilder from './components/workflows/WorkflowBuilder'
import RAGInterface from './components/rag/RAGInterface'
import Settings from './components/Settings'

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/chat" element={<AgentChat />} />
        <Route path="/workflows" element={<WorkflowBuilder />} />
        <Route path="/rag" element={<RAGInterface />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </Layout>
  )
}

export default App
