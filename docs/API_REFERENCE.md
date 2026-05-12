# API Reference

## Base URL
```
http://localhost:8000
```

## Endpoints

### Health Check
```
GET /health
```
Response:
```json
{
  "status": "healthy",
  "services": {"api": "up", "database": "connected", "rag": "ready"}
}
```

### Research Agent
```
POST /agents/research
```
Body:
```json
{
  "task": "Research latest AI trends",
  "context": "Focus on multi-agent systems",
  "llm_provider": "mock"
}
```

### Writer Agent
```
POST /agents/write
```
Body:
```json
{
  "task": "Write a blog post about RAG",
  "context": "Technical audience",
  "llm_provider": "mock"
}
```

### Coder Agent
```
POST /agents/code
```
Body:
```json
{
  "task": "Create a REST API client",
  "language": "python",
  "requirements": "Include error handling"
}
```

### QA Agent
```
POST /agents/qa
```
Body:
```json
{
  "content": "Content to review...",
  "content_type": "code"
}
```

### Execute Workflow
```
POST /workflows/execute
```
Body:
```json
{
  "workflow_type": "research_report",
  "topic": "AI in Healthcare",
  "llm_provider": "mock"
}
```
Workflow types: `research_report`, `code_project`, `content_creation`, `full_stack`

### RAG Query
```
POST /rag/query
```
Body:
```json
{
  "query": "What is Python used for?",
  "top_k": 5
}
```

### RAG Ingest
```
POST /rag/ingest
```
Body:
```json
{
  "text": "Document content here...",
  "source": "my_document"
}
```

### System Stats
```
GET /stats
```

### Execution Logs
```
GET /logs?agent=research&limit=50
```
