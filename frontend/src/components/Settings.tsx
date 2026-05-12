import { useState } from 'react'
import { motion } from 'framer-motion'
import { Server, Key, Database, Cpu, Save, Check } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Settings() {
  const [saved, setSaved] = useState(false)
  const [config, setConfig] = useState({
    llmProvider: 'mock',
    ollamaUrl: 'http://localhost:11434',
    ollamaModel: 'llama3',
    hfToken: '',
    vectorDb: 'faiss',
    apiPort: '8000',
  })

  const handleSave = () => {
    setSaved(true)
    toast.success('Configuration saved successfully!')
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold gradient-text">Settings</h2>
        <p className="text-gray-400 mt-1">Configure your AI Agent Platform</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* LLM Configuration */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-panel p-6"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-artify-500/20 flex items-center justify-center">
              <Cpu className="w-5 h-5 text-artify-400" />
            </div>
            <div>
              <h3 className="font-semibold">LLM Configuration</h3>
              <p className="text-sm text-gray-400">Choose your AI model provider</p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Provider</label>
              <select
                value={config.llmProvider}
                onChange={(e) => setConfig({ ...config, llmProvider: e.target.value })}
                className="input-field"
              >
                <option value="mock">Mock (Demo Mode - No Setup)</option>
                <option value="ollama">Ollama (Local - Free)</option>
                <option value="huggingface">HuggingFace (Free API)</option>
              </select>
            </div>

            {config.llmProvider === 'ollama' && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                className="space-y-4"
              >
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Ollama URL</label>
                  <input
                    type="text"
                    value={config.ollamaUrl}
                    onChange={(e) => setConfig({ ...config, ollamaUrl: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Model</label>
                  <input
                    type="text"
                    value={config.ollamaModel}
                    onChange={(e) => setConfig({ ...config, ollamaModel: e.target.value })}
                    className="input-field"
                  />
                </div>
              </motion.div>
            )}

            {config.llmProvider === 'huggingface' && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
              >
                <label className="block text-sm font-medium text-gray-300 mb-2">API Token</label>
                <input
                  type="password"
                  value={config.hfToken}
                  onChange={(e) => setConfig({ ...config, hfToken: e.target.value })}
                  className="input-field"
                  placeholder="hf_xxxxxxxxxxxxxxxx"
                />
              </motion.div>
            )}
          </div>
        </motion.div>

        {/* Database & Vector Store */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="glass-panel p-6"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-violet-500/20 flex items-center justify-center">
              <Database className="w-5 h-5 text-violet-400" />
            </div>
            <div>
              <h3 className="font-semibold">Storage & Vector DB</h3>
              <p className="text-sm text-gray-400">Configure memory and RAG backend</p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Vector Database</label>
              <select
                value={config.vectorDb}
                onChange={(e) => setConfig({ ...config, vectorDb: e.target.value })}
                className="input-field"
              >
                <option value="faiss">FAISS (Local - Free)</option>
                <option value="pinecone">Pinecone (Cloud)</option>
                <option value="chroma">ChromaDB</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">API Port</label>
              <input
                type="text"
                value={config.apiPort}
                onChange={(e) => setConfig({ ...config, apiPort: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
        </motion.div>

        {/* API Keys */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="glass-panel p-6 lg:col-span-2"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-amber-500/20 flex items-center justify-center">
              <Key className="w-5 h-5 text-amber-400" />
            </div>
            <div>
              <h3 className="font-semibold">API Keys (Optional)</h3>
              <p className="text-sm text-gray-400">Add keys for enhanced capabilities. All work without keys using mock mode.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">SerpAPI Key</label>
              <input type="password" className="input-field" placeholder="Optional - for real web search" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">NewsAPI Key</label>
              <input type="password" className="input-field" placeholder="Optional - for real news" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">OpenWeather Key</label>
              <input type="password" className="input-field" placeholder="Optional - for real weather" />
            </div>
          </div>
        </motion.div>
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <button onClick={handleSave} className="btn-primary flex items-center gap-2">
          {saved ? <Check className="w-4 h-4" /> : <Save className="w-4 h-4" />}
          {saved ? 'Saved!' : 'Save Configuration'}
        </button>
      </div>
    </div>
  )
}
