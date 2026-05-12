#!/bin/bash
# Setup script for Artify AI Agent Platform

set -e

echo "🚀 Setting up Artify AI Agent Platform..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create data directories
echo "Creating directories..."
mkdir -p data logs

# Copy environment file
echo "Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file from example"
fi

# Run tests
echo "Running tests..."
pytest tests/ -v || true

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your configuration"
echo "  2. Run demo: python main.py --demo"
echo "  3. Run interactive: python main.py"
echo "  4. Start API: python main.py --api"
