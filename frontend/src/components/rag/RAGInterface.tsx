import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search,
  Upload,
  Database,
  FileText,
  Loader2,
  CheckCircle2,
  AlertCircle,
  BookOpen,
  Sparkles,
  Trash2,
  Plus
} from 'lucide-react'
import { ragApi } from '../../services/api'
import type { RAGResult } from '../../types'
import toast from 'react-hot-toast'

interface Document {
  id: string
  source: string
  chunks: number
  timestamp: string
}

export default function RAGInterface() {
  const [query, setQuery] = useState('')
  const [queryResult, setQueryResult] = useState<RAGResult | null>(null)
  const [queryLoading, setQueryLoading] = useState(false)

  const [newDoc, setNewDoc] = useState('')
  const [docSource, setDocSource] = useState('')
  const [ingestLoading, setIngestLoading] = useState(false)

  const [documents, setDocuments] = useState<Document[]>([
    { id: '1', source: 'healthcare_ai.txt', chunks: 3, timestamp: '2024-01-15' },
    { id: '2', source: 'sample_knowledge.txt', chunks: 5, timestamp: '2024-01-15' },
  ])

  const handleQuery = async () => {
    if (!query.trim()) return

    setQueryLoading(true)
    setQueryResult(null)

    try {
      const result = await ragApi.query(query)
      setQueryResult(result)
    } catch (error) {
      toast.error('Query failed')
    } finally {
      setQueryLoading(false)
    }
  }

  const handleIngest = async () => {
    if (!newDoc.trim()) {
      toast.error('Please enter document content')
      return
    }

    setIngestLoading(true)

    try {
      const result = await ragApi.ingest(newDoc, docSource || 'user_upload')
      const newDocument: Document = {
        id: Date.now().toString(),
        source: docSource || 'user_upload_' + Date.now(),
        chunks: result.chunks_created,
        timestamp: new Date().toISOString().split('T')[0],
      }
      setDocuments((prev) => [newDocument, ...prev])
      setNewDoc('')
      setDocSource('')
      toast.success('Document ingested successfully!')
    } catch (error) {
      toast.error('Ingestion failed')
    } finally {
      setIngestLoading(false)
    }
  }

  const handleDelete = (id: string) => {
    setDocuments((prev) => prev.filter((d) => d.id !== id))
    toast.success('Document removed')
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold gradient-text">Knowledge Base</h2>
        <p className="text-gray-400 mt-1">RAG-powered document retrieval and semantic search</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Query Section */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="glass-panel p-6"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-artify-500/20 flex items-center justify-center">
              <Search className="w-5 h-5 text-artify-400" />
            </div>
            <div>
              <h3 className="font-semibold">Query Knowledge Base</h3>
              <p className="text-sm text-gray-400">Ask questions about your documents</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="flex gap-3">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g., What is AI used for in healthcare?"
                className="input-field flex-1"
                onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
              />
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={handleQuery}
                disabled={queryLoading || !query.trim()}
                className="btn-primary flex items-center gap-2"
              >
                {queryLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Search className="w-4 h-4" />
                )}
                Query
              </motion.button>
            </div>

            <AnimatePresence>
              {queryResult && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="space-y-4"
                >
                  {/* Confidence */}
                  <div className="flex items-center gap-4">
                    <div className="flex-1">
                      <div className="flex justify-between text-xs text-gray-500 mb-1">
                        <span>Confidence</span>
                        <span>{Math.round(queryResult.confidence * 100)}%</span>
                      </div>
                      <div className="h-2 bg-dark-600 rounded-full overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: queryResult.confidence * 100 + '%' }}
                          transition={{ duration: 0.5 }}
                          className={`h-full rounded-full ${
                            queryResult.confidence > 0.7
                              ? 'bg-emerald-500'
                              : queryResult.confidence > 0.4
                              ? 'bg-amber-500'
                              : 'bg-rose-500'
                          }`}
                        />
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-gray-500">Sources</p>
                      <p className="text-sm font-medium">{queryResult.retrieved_chunks}</p>
                    </div>
                  </div>

                  {/* Sources */}
                  {queryResult.sources.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {queryResult.sources.map((source, i) => (
                        <span
                          key={i}
                          className="px-3 py-1 bg-dark-700/50 rounded-full text-xs text-gray-400 border border-white/5"
                        >
                          {source.source} ({Math.round(source.score * 100)}%)
                        </span>
                      ))}
                    </div>
                  )}

                  {/* Context */}
                  <div className="bg-dark-900/50 rounded-xl p-4 border border-white/5">
                    <h4 className="text-sm font-medium text-gray-300 mb-2 flex items-center gap-2">
                      <BookOpen className="w-4 h-4 text-artify-400" />
                      Retrieved Context
                    </h4>
                    <p className="text-sm text-gray-400 leading-relaxed whitespace-pre-wrap">
                      {queryResult.answer_context}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>

        {/* Ingest Section */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.1 }}
          className="glass-panel p-6"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-violet-500/20 flex items-center justify-center">
              <Upload className="w-5 h-5 text-violet-400" />
            </div>
            <div>
              <h3 className="font-semibold">Ingest Document</h3>
              <p className="text-sm text-gray-400">Add documents to the knowledge base</p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Source Name</label>
              <input
                type="text"
                value={docSource}
                onChange={(e) => setDocSource(e.target.value)}
                placeholder="e.g., medical_journal"
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Document Content</label>
              <textarea
                value={newDoc}
                onChange={(e) => setNewDoc(e.target.value)}
                placeholder="Paste your document content here..."
                className="input-field resize-none h-32"
              />
            </div>

            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={handleIngest}
              disabled={ingestLoading || !newDoc.trim()}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {ingestLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Ingesting...
                </>
              ) : (
                <>
                  <Plus className="w-4 h-4" />
                  Ingest Document
                </>
              )}
            </motion.button>
          </div>
        </motion.div>
      </div>

      {/* Document List */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="glass-panel p-6"
      >
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-dark-700 flex items-center justify-center">
              <Database className="w-5 h-5 text-gray-400" />
            </div>
            <div>
              <h3 className="font-semibold">Documents</h3>
              <p className="text-sm text-gray-400">{documents.length} documents in knowledge base</p>
            </div>
          </div>
        </div>

        <div className="space-y-2">
          {documents.map((doc) => (
            <motion.div
              key={doc.id}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center gap-4 p-4 rounded-xl bg-dark-700/30 border border-white/5 hover:bg-dark-700/50 transition-colors group"
            >
              <div className="w-10 h-10 rounded-lg bg-violet-500/10 flex items-center justify-center flex-shrink-0">
                <FileText className="w-5 h-5 text-violet-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">{doc.source}</p>
                <div className="flex items-center gap-3 mt-1">
                  <span className="text-xs text-gray-500">{doc.chunks} chunks</span>
                  <span className="text-xs text-gray-600">·</span>
                  <span className="text-xs text-gray-500">{doc.timestamp}</span>
                </div>
              </div>
              <button
                onClick={() => handleDelete(doc.id)}
                className="p-2 rounded-lg hover:bg-rose-500/10 text-gray-500 hover:text-rose-400 transition-colors opacity-0 group-hover:opacity-100"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </motion.div>
          ))}

          {documents.length === 0 && (
            <div className="text-center py-12">
              <Database className="w-12 h-12 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-500">No documents yet</p>
              <p className="text-sm text-gray-600 mt-1">Ingest your first document to get started</p>
            </div>
          )}
        </div>
      </motion.div>
    </div>
  )
}
