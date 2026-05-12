"""
Performance Monitoring & Optimization System
Tracks latency, accuracy, cost, and resource usage.
Implements optimization recommendations and alerting.
"""
import time
import psutil
import json
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import threading

@dataclass
class MetricEntry:
    """Single metric measurement."""
    timestamp: float
    value: float
    tags: Dict = field(default_factory=dict)

class PerformanceMonitor:
    """
    Production monitoring system for AI agents.

    Tracks:
    - Latency (per task, per agent)
    - Token usage and cost
    - Memory and CPU usage
    - Success/failure rates
    - Cache hit rates

    Provides:
    - Real-time dashboards
    - Optimization alerts
    - Performance regression detection
    """

    def __init__(self):
        self.metrics = defaultdict(list)
        self.active_tasks = {}
        self.lock = threading.Lock()
        self.start_time = time.time()

        # Thresholds for alerts
        self.alert_thresholds = {
            "latency_ms": 5000,  # 5 seconds
            "memory_mb": 1024,   # 1GB
            "cpu_percent": 80,
            "error_rate": 0.1    # 10%
        }

    def start_task(self, task_type: str, task_id: str):
        """Mark task start time."""
        with self.lock:
            self.active_tasks[task_id] = {
                "type": task_type,
                "start_time": time.time(),
                "metrics": {}
            }

    def end_task(self, task_id: str, success: bool = True):
        """Mark task end and record metrics."""
        with self.lock:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                latency = (time.time() - task["start_time"]) * 1000

                self.metrics[f"{task['type']}_latency"].append(
                    MetricEntry(time.time(), latency, {"success": success})
                )
                self.metrics[f"{task['type']}_success"].append(
                    MetricEntry(time.time(), 1.0 if success else 0.0)
                )

                # System metrics
                self._record_system_metrics(task_id)

                del self.active_tasks[task_id]

    def _record_system_metrics(self, task_id: str):
        """Record system resource usage."""
        try:
            memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            cpu = psutil.Process().cpu_percent()

            self.metrics["memory_mb"].append(MetricEntry(time.time(), memory))
            self.metrics["cpu_percent"].append(MetricEntry(time.time(), cpu))
        except:
            pass

    def record_token_usage(self, tokens: int, cost: float = 0.0):
        """Record LLM token usage."""
        self.metrics["tokens"].append(MetricEntry(time.time(), tokens))
        self.metrics["cost_usd"].append(MetricEntry(time.time(), cost))

    def record_cache_hit(self, hit: bool):
        """Record cache hit/miss."""
        self.metrics["cache_hits"].append(MetricEntry(time.time(), 1.0 if hit else 0.0))

    def get_stats(self) -> Dict:
        """Get comprehensive monitoring statistics."""
        stats = {
            "uptime_seconds": time.time() - self.start_time,
            "total_tasks": len(self.metrics.get("research_latency", [])) + 
                          len(self.metrics.get("writing_latency", [])) +
                          len(self.metrics.get("coding_latency", [])) +
                          len(self.metrics.get("qa_latency", [])),
            "agents": {}
        }

        # Per-agent stats
        for agent_type in ["research", "writing", "coding", "qa", "workflow"]:
            latencies = [m.value for m in self.metrics.get(f"{agent_type}_latency", [])]
            successes = [m.value for m in self.metrics.get(f"{agent_type}_success", [])]

            if latencies:
                stats["agents"][agent_type] = {
                    "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
                    "min_latency_ms": round(min(latencies), 2),
                    "max_latency_ms": round(max(latencies), 2),
                    "total_calls": len(latencies),
                    "success_rate": round(sum(successes) / len(successes) * 100, 1) if successes else 0,
                    "error_rate": round((1 - sum(successes) / len(successes)) * 100, 1) if successes else 0
                }

        # System stats
        memory_metrics = [m.value for m in self.metrics.get("memory_mb", [])]
        if memory_metrics:
            stats["system"] = {
                "avg_memory_mb": round(sum(memory_metrics) / len(memory_metrics), 2),
                "max_memory_mb": round(max(memory_metrics), 2),
                "current_memory_mb": round(memory_metrics[-1], 2) if memory_metrics else 0
            }

        # Token and cost
        tokens = [m.value for m in self.metrics.get("tokens", [])]
        costs = [m.value for m in self.metrics.get("cost_usd", [])]
        if tokens:
            stats["llm"] = {
                "total_tokens": sum(tokens),
                "avg_tokens_per_call": round(sum(tokens) / len(tokens), 0),
                "total_cost_usd": round(sum(costs), 4)
            }

        # Cache stats
        cache_hits = [m.value for m in self.metrics.get("cache_hits", [])]
        if cache_hits:
            stats["cache"] = {
                "hit_rate": round(sum(cache_hits) / len(cache_hits) * 100, 1),
                "total_requests": len(cache_hits)
            }

        return stats

    def get_optimization_recommendations(self) -> List[str]:
        """Generate optimization recommendations based on metrics."""
        recommendations = []
        stats = self.get_stats()

        # Latency recommendations
        for agent, metrics in stats.get("agents", {}).items():
            if metrics.get("avg_latency_ms", 0) > self.alert_thresholds["latency_ms"]:
                recommendations.append(
                    f"HIGH LATENCY: {agent} agent avg latency ({metrics['avg_latency_ms']}ms) exceeds threshold. "
                    "Consider: caching responses, using lighter models, or parallel processing."
                )

            if metrics.get("error_rate", 0) > self.alert_thresholds["error_rate"] * 100:
                recommendations.append(
                    f"HIGH ERROR RATE: {agent} agent error rate ({metrics['error_rate']}%) exceeds threshold. "
                    "Consider: adding retry logic, input validation, or fallback models."
                )

        # Memory recommendations
        sys_stats = stats.get("system", {})
        if sys_stats.get("max_memory_mb", 0) > self.alert_thresholds["memory_mb"]:
            recommendations.append(
                f"HIGH MEMORY: Peak memory usage ({sys_stats['max_memory_mb']}MB) exceeds threshold. "
                "Consider: clearing caches, reducing batch sizes, or using streaming."
            )

        # Cost recommendations (if using paid APIs)
        llm_stats = stats.get("llm", {})
        if llm_stats.get("total_cost_usd", 0) > 1.0:
            recommendations.append(
                f"COST ALERT: Total cost (${llm_stats['total_cost_usd']}) accumulating. "
                "Consider: using local models (Ollama), caching, or batching requests."
            )

        if not recommendations:
            recommendations.append("All systems operating within normal parameters. No optimizations needed.")

        return recommendations

    def export_metrics(self, filepath: str):
        """Export metrics to JSON for external analysis."""
        export_data = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.get_stats(),
            "recommendations": self.get_optimization_recommendations(),
            "raw_metrics": {
                k: [{"t": m.timestamp, "v": m.value, **m.tags} for m in v]
                for k, v in self.metrics.items()
            }
        }

        with open(filepath, "w") as f:
            json.dump(export_data, f, indent=2)

        return filepath
