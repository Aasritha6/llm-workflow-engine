"""
FastAPI REST API for AI Agent Platform
Production-ready API with endpoints for all agent operations.
Serves both API and frontend static files.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional
import time
import uuid
import os

from src.workflows import MultiAgentCrew
from src.agents import ResearchAgent, WriterAgent, CoderAgent, QAAgent
from src.rag import RAGSystem
from src.tools import DatabaseManager
from src.monitoring.performance_monitor import PerformanceMonitor

# Pydantic v2 models
class TaskRequest(BaseModel):
    task: str
    context: Optional[str] = Field(default="")
    llm_provider: Optional[str] = Field(default="mock")

class WorkflowRequest(BaseModel):
    workflow_type: str
    topic: Optional[str] = Field(default="")
    project_description: Optional[str] = Field(default="")
    llm_provider: Optional[str] = Field(default="mock")

class RAGQueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = Field(default=5)

class RAGIngestRequest(BaseModel):
    text: str
    source: Optional[str] = Field(default="api_upload")

class CodeRequest(BaseModel):
    task: str
    language: Optional[str] = Field(default="python")
    requirements: Optional[str] = Field(default="")

class ReviewRequest(BaseModel):
    content: str
    content_type: Optional[str] = Field(default="general")

# Initialize FastAPI
app = FastAPI(
    title="Artify AI Agent Platform API",
    description="Production API for multi-agent AI workflows, RAG, and tool integration",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Global instances
crew = MultiAgentCrew(llm_provider="mock")
rag_system = RAGSystem()
db = DatabaseManager()
monitor = PerformanceMonitor()

# API Routes
@app.get("/api/")
def root():
    return {
        "status": "running",
        "service": "Artify AI Agent Platform",
        "version": "1.0.0",
        "endpoints": [
            "/api/agents/research",
            "/api/agents/write",
            "/api/agents/code",
            "/api/agents/qa",
            "/api/workflows/execute",
            "/api/rag/query",
            "/api/rag/ingest",
            "/api/health",
            "/api/stats"
        ]
    }

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "services": {
            "api": "up",
            "database": "connected",
            "rag": "ready"
        }
    }

@app.post("/api/agents/research")
def research(request: TaskRequest):
    agent = ResearchAgent(llm_provider=request.llm_provider, use_mock_tools=True)
    result = agent.execute(request.task, context=request.context)
    return {
        "success": result.success,
        "content": result.content,
        "latency_ms": result.latency_ms,
        "tokens_used": result.tokens_used,
        "metadata": result.metadata
    }

@app.post("/api/agents/write")
def write(request: TaskRequest):
    agent = WriterAgent(llm_provider=request.llm_provider)
    result = agent.execute(request.task, research_input=request.context)
    return {
        "success": result.success,
        "content": result.content,
        "latency_ms": result.latency_ms,
        "tokens_used": result.tokens_used
    }

@app.post("/api/agents/code")
def code(request: CodeRequest):
    agent = CoderAgent(llm_provider="mock")
    result = agent.execute(request.task, language=request.language, requirements=request.requirements)
    return {
        "success": result.success,
        "content": result.content,
        "latency_ms": result.latency_ms,
        "tokens_used": result.tokens_used
    }

@app.post("/api/agents/qa")
def qa_review(request: ReviewRequest):
    agent = QAAgent(llm_provider="mock")
    result = agent.execute("Review content", content=request.content)
    return {
        "success": result.success,
        "content": result.content,
        "latency_ms": result.latency_ms
    }

@app.post("/api/workflows/execute")
def execute_workflow(request: WorkflowRequest):
    workflow_id = f"wf_{uuid.uuid4().hex[:8]}"

    if request.workflow_type == "research_report":
        tasks = crew.create_workflow("research_report", topic=request.topic or request.project_description)
    elif request.workflow_type == "code_project":
        tasks = crew.create_workflow("code_project", project_description=request.project_description or request.topic)
    elif request.workflow_type == "content_creation":
        tasks = crew.create_workflow("content_creation", topic=request.topic)
    elif request.workflow_type == "full_stack":
        tasks = crew.create_workflow("full_stack", project=request.project_description or request.topic)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown workflow type: {request.workflow_type}")

    result = crew.execute_workflow(tasks)

    return {
        "workflow_id": result.workflow_id,
        "success": result.success,
        "execution_time_ms": result.execution_time_ms,
        "metrics": result.metrics,
        "final_output": result.final_output,
        "task_statuses": [
            {"id": t.id, "status": t.status.value, "agent": t.agent_type}
            for t in result.tasks
        ]
    }

@app.post("/api/rag/query")
def rag_query(request: RAGQueryRequest):
    result = rag_system.query(request.query, top_k=request.top_k)
    return result

@app.post("/api/rag/ingest")
def rag_ingest(request: RAGIngestRequest):
    chunks = rag_system.ingest_document(request.text, source=request.source)
    return {
        "success": True,
        "chunks_created": chunks,
        "source": request.source
    }

@app.get("/api/stats")
def get_stats():
    return {
        "monitor": monitor.get_stats(),
        "crew": crew.get_stats(),
        "database": db.get_stats(),
        "rag": rag_system.get_stats()
    }

@app.get("/api/logs")
def get_logs(agent: str = None, limit: int = 50):
    logs = db.get_logs(agent_name=agent, limit=limit)
    return {"logs": logs, "count": len(logs)}

# Serve frontend static files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
if os.path.exists(frontend_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_path, "assets")), name="assets")

    @app.get("/{path:path}")
    async def serve_frontend(path: str):
        index_file = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "Frontend not built. Run 'cd frontend && npm run build'"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
