import { useState, useEffect, useCallback } from 'react'
import { statsApi } from '../services/api'
import type { SystemStats } from '../types'

export function useStats(refreshInterval = 5000) {
  const [stats, setStats] = useState<SystemStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchStats = useCallback(async () => {
    try {
      const data = await statsApi.getStats()
      setStats(data)
      setError(null)
    } catch (err) {
      setError('Failed to fetch stats')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, refreshInterval)
    return () => clearInterval(interval)
  }, [fetchStats, refreshInterval])

  return { stats, loading, error, refresh: fetchStats }
}
