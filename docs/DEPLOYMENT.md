# Deployment Guide

## Local Development (Free)

### Prerequisites
```bash
# Python 3.8+
python --version

# Install dependencies
pip install -r requirements.txt
```

### Option 1: Mock Mode (No external dependencies)
```bash
# Run interactive CLI
python main.py

# Or run demo
python main.py --demo

# Or start API server
python main.py --api --port 8000
```

### Option 2: With Ollama (Recommended for real AI)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model
ollama pull llama3

# Start Ollama
ollama serve

# Update .env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Run
python main.py --api
```

### Option 3: With HuggingFace (Free API tier)
```bash
# Get free token from huggingface.co/settings/tokens
# Update .env
LLM_PROVIDER=huggingface
HUGGINGFACE_API_TOKEN=your_token_here

# Run
python main.py --api
```

## Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "main.py", "--api", "--port", "8000"]
```

### Build & Run
```bash
docker build -t artify-ai .
docker run -p 8000:8000 artify-ai
```

## Cloud Deployment

### AWS (Free Tier)
```bash
# Use AWS Lambda + API Gateway for serverless
# Or EC2 t2.micro (750 hours/month free)
```

### Google Cloud (Free Tier)
```bash
# Cloud Run (2 million requests/month free)
# Or Compute Engine f1-micro (always free)
```

### Railway / Render (Free Tiers)
```bash
# Connect GitHub repo for auto-deployment
# Free tier includes 500 hours/month
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| LLM_PROVIDER | LLM backend (ollama/huggingface/mock) | mock |
| OLLAMA_BASE_URL | Ollama server URL | http://localhost:11434 |
| OLLAMA_MODEL | Model name | llama3 |
| VECTOR_DB | Vector database type | faiss |
| DATABASE_URL | SQLite database path | sqlite:///data/agent_memory.db |
| API_HOST | API bind address | 0.0.0.0 |
| API_PORT | API port | 8000 |
