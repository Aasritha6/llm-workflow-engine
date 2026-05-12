#!/bin/bash
# Test runner script

echo "🧪 Running Artify AI Agent Tests..."

# Activate virtual environment if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run tests with coverage
pytest tests/ -v --tb=short --color=yes

echo ""
echo "✅ Tests complete!"
