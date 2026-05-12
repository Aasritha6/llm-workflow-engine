"""
Multi-Agent Collaboration System (CrewAI-style)
Orchestrates multiple agents to work together on complex tasks.
Implements workflow automation, task delegation, and result aggregation.
"""
import time
import json
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from src.agents import ResearchAgent, WriterAgent, CoderAgent, QAAgent, AgentResponse
from src.memory import ConversationMemory
from src.monitoring.performance_monitor import PerformanceMonitor
from src.tools import DatabaseManager

class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    REVIEWING = "reviewing"

@dataclass
class Task:
    """Workflow task definition."""
    id: str
    description: str
    agent_type: str
    dependencies: List[str] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: str = None
    metadata: Dict = field(default_factory=dict)

@dataclass
class WorkflowResult:
    """Complete workflow execution result."""
    workflow_id: str
    tasks: List[Task]
    final_output: str
    execution_time_ms: float
    success: bool
    agent_outputs: Dict[str, List[AgentResponse]]
    metrics: Dict

class MultiAgentCrew:
    """
    Production Multi-Agent System.

    Features:
    - Dynamic task allocation
    - Dependency resolution
    - Parallel execution where possible
    - Quality gates with QA agent
    - Automatic retry logic
    - Cost and latency tracking
    """

    def __init__(self, 
                 llm_provider: str = "mock",
                 enable_qa: bool = True,
                 max_retries: int = 2):

        self.llm_provider = llm_provider
        self.enable_qa = enable_qa
        self.max_retries = max_retries

        # Initialize agents
        self.agents = {
            "research": ResearchAgent(llm_provider=llm_provider, use_mock_tools=True),
            "writer": WriterAgent(llm_provider=llm_provider),
            "coder": CoderAgent(llm_provider=llm_provider),
            "qa": QAAgent(llm_provider=llm_provider)
        }

        # Shared memory
        self.shared_memory = ConversationMemory()

        # Monitoring
        self.monitor = PerformanceMonitor()

        # Database logging
        self.db = DatabaseManager()

        # Workflow tracking
        self.active_workflows = {}

    def create_workflow(self, workflow_type: str, **params) -> List[Task]:
        """
        Create predefined workflow templates.

        Types:
        - "research_report": Research -> Write -> QA
        - "code_project": Research -> Code -> QA -> Document
        - "content_creation": Research -> Write -> QA
        - "full_stack": Research -> Code -> Write -> QA
        """
        workflow_id = f"wf_{workflow_type}_{int(time.time())}"

        if workflow_type == "research_report":
            return self._research_report_workflow(workflow_id, **params)
        elif workflow_type == "code_project":
            return self._code_project_workflow(workflow_id, **params)
        elif workflow_type == "content_creation":
            return self._content_creation_workflow(workflow_id, **params)
        elif workflow_type == "full_stack":
            return self._full_stack_workflow(workflow_id, **params)
        else:
            raise ValueError(f"Unknown workflow type: {workflow_type}")

    def _research_report_workflow(self, workflow_id: str, topic: str, **kwargs) -> List[Task]:
        """Research report workflow."""
        return [
            Task(id=f"{workflow_id}_research", description=f"Research: {topic}", agent_type="research"),
            Task(id=f"{workflow_id}_write", description=f"Write report on: {topic}", agent_type="writer", dependencies=[f"{workflow_id}_research"]),
            Task(id=f"{workflow_id}_qa", description=f"QA review of report on: {topic}", agent_type="qa", dependencies=[f"{workflow_id}_write"])
        ]

    def _code_project_workflow(self, workflow_id: str, project_description: str, **kwargs) -> List[Task]:
        """Code project workflow."""
        return [
            Task(id=f"{workflow_id}_research", description=f"Research for: {project_description}", agent_type="research"),
            Task(id=f"{workflow_id}_code", description=f"Implement: {project_description}", agent_type="coder", dependencies=[f"{workflow_id}_research"]),
            Task(id=f"{workflow_id}_qa", description=f"Code review", agent_type="qa", dependencies=[f"{workflow_id}_code"]),
            Task(id=f"{workflow_id}_docs", description=f"Documentation", agent_type="writer", dependencies=[f"{workflow_id}_qa"])
        ]

    def _content_creation_workflow(self, workflow_id: str, topic: str, **kwargs) -> List[Task]:
        """Content creation workflow."""
        return [
            Task(id=f"{workflow_id}_research", description=f"Research: {topic}", agent_type="research"),
            Task(id=f"{workflow_id}_write", description=f"Create content about: {topic}", agent_type="writer", dependencies=[f"{workflow_id}_research"]),
            Task(id=f"{workflow_id}_qa", description=f"Content review", agent_type="qa", dependencies=[f"{workflow_id}_write"])
        ]

    def _full_stack_workflow(self, workflow_id: str, project: str, **kwargs) -> List[Task]:
        """Full stack development workflow."""
        return [
            Task(id=f"{workflow_id}_research", description=f"Research architecture for: {project}", agent_type="research"),
            Task(id=f"{workflow_id}_code", description=f"Develop: {project}", agent_type="coder", dependencies=[f"{workflow_id}_research"]),
            Task(id=f"{workflow_id}_write", description=f"Technical documentation", agent_type="writer", dependencies=[f"{workflow_id}_code"]),
            Task(id=f"{workflow_id}_qa", description=f"Final QA", agent_type="qa", dependencies=[f"{workflow_id}_write"])
        ]

    def execute_workflow(self, tasks: List[Task]) -> WorkflowResult:
        """
        Execute workflow with dependency resolution.
        Uses topological sort for execution order.
        """
        workflow_id = tasks[0].id.split("_research")[0] if "_research" in tasks[0].id else f"wf_{int(time.time())}"
        start_time = time.time()

        self.monitor.start_task("workflow", workflow_id)

        # Build dependency graph
        task_map = {t.id: t for t in tasks}
        completed = set()
        agent_outputs = {agent: [] for agent in self.agents.keys()}

        # Execute tasks in dependency order
        while len(completed) < len(tasks):
            ready_tasks = [
                t for t in tasks 
                if t.id not in completed and all(d in completed for d in t.dependencies)
            ]

            if not ready_tasks:
                # Circular dependency or error
                break

            for task in ready_tasks:
                task.status = TaskStatus.IN_PROGRESS

                # Execute task with retry logic
                for attempt in range(self.max_retries + 1):
                    try:
                        result = self._execute_single_task(task, agent_outputs)
                        task.result = result
                        task.status = TaskStatus.COMPLETED

                        if task.agent_type in agent_outputs:
                            agent_outputs[task.agent_type].append(result)

                        break
                    except Exception as e:
                        task.error = str(e)
                        if attempt == self.max_retries:
                            task.status = TaskStatus.FAILED
                        else:
                            time.sleep(1)  # Brief delay before retry

                completed.add(task.id)

                # Log to database
                self.db.log_execution(
                    agent_name=task.agent_type,
                    task=task.description,
                    status=task.status.value,
                    result=str(task.result.content[:500]) if hasattr(task.result, 'content') else str(task.result)[:500],
                    metadata={"workflow_id": workflow_id, "attempts": attempt + 1}
                )

        # Compile final output
        final_output = self._compile_output(tasks, agent_outputs)

        execution_time = (time.time() - start_time) * 1000

        # Calculate metrics
        metrics = {
            "total_tasks": len(tasks),
            "completed": sum(1 for t in tasks if t.status == TaskStatus.COMPLETED),
            "failed": sum(1 for t in tasks if t.status == TaskStatus.FAILED),
            "execution_time_ms": execution_time,
            "total_tokens": sum(
                r.tokens_used 
                for outputs in agent_outputs.values() 
                for r in outputs 
                if hasattr(r, 'tokens_used')
            ),
            "total_cost": sum(
                r.cost_usd 
                for outputs in agent_outputs.values() 
                for r in outputs 
                if hasattr(r, 'cost_usd')
            )
        }

        self.monitor.end_task("workflow", metrics["failed"] == 0)

        result = WorkflowResult(
            workflow_id=workflow_id,
            tasks=tasks,
            final_output=final_output,
            execution_time_ms=execution_time,
            success=metrics["failed"] == 0,
            agent_outputs=agent_outputs,
            metrics=metrics
        )

        self.active_workflows[workflow_id] = result
        return result

    def _execute_single_task(self, task: Task, previous_outputs: Dict) -> AgentResponse:
        """Execute a single task with the appropriate agent."""
        agent = self.agents.get(task.agent_type)
        if not agent:
            raise ValueError(f"Unknown agent type: {task.agent_type}")

        # Gather context from previous tasks
        context = ""
        if task.dependencies:
            for dep_id in task.dependencies:
                # Find dependency task result
                for t in self.active_workflows.values():
                    for completed_task in t.tasks:
                        if completed_task.id == dep_id and completed_task.result:
                            if hasattr(completed_task.result, 'content'):
                                context += "\n\nPrevious Output (" + completed_task.agent_type + "):\n" + str(completed_task.result.content[:1000])

        # Execute based on agent type
        if task.agent_type == "research":
            return agent.execute(task.description, context=context)
        elif task.agent_type == "writer":
            return agent.execute(task.description, research_input=context)
        elif task.agent_type == "coder":
            return agent.execute(task.description, requirements=context)
        elif task.agent_type == "qa":
            return agent.execute("Quality review", content=context, requirements="Check accuracy and completeness")
        else:
            return agent.execute(task.description)

    def _compile_output(self, tasks: List[Task], agent_outputs: Dict) -> str:
        """Compile final output from all task results."""
        sections = []
        sections.append("# Multi-Agent Workflow Output\n")
        sections.append(f"**Generated**: {datetime.now().isoformat()}\n")
        sections.append(f"**Agents Used**: {', '.join(k for k, v in agent_outputs.items() if v)}\n")
        sections.append("---\n")

        for task in tasks:
            if task.result and hasattr(task.result, 'content'):
                sections.append(f"\n## [{task.agent_type.upper()}] {task.description}\n")
                sections.append(task.result.content)
                sections.append("\n---\n")

        return "\n".join(sections)

    def get_workflow_status(self, workflow_id: str) -> Optional[WorkflowResult]:
        """Get status of running or completed workflow."""
        return self.active_workflows.get(workflow_id)

    def get_stats(self) -> Dict:
        """Get crew statistics."""
        return {
            "active_workflows": len(self.active_workflows),
            "agents": {name: agent.get_stats() for name, agent in self.agents.items()},
            "monitor": self.monitor.get_stats(),
            "db_stats": self.db.get_stats()
        }
