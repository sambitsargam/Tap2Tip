#!/bin/bash

# Tap2Tip Development Setup Script
# This script sets up the development environment for Tap2Tip

set -e  # Exit on any error

echo "🚀 Setting up Tap2Tip development environment..."

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.9"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 3.9+ is required. Current version: $python_version"
    exit 1
fi

echo "✅ Python version check passed: $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Install development tools
echo "🛠️  Installing development tools..."
pip install pre-commit flake8 black mypy isort

# Setup pre-commit hooks
echo "🪝 Setting up pre-commit hooks..."
pre-commit install

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "📄 Creating .env file from example..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before running the application"
fi

# Check if PostgreSQL is available
if command -v psql >/dev/null 2>&1; then
    echo "✅ PostgreSQL client found"
    
    # Check if we can connect to database
    if [ -f ".env" ]; then
        source .env
        if [ ! -z "$DATABASE_URL" ]; then
            echo "🗄️  Testing database connection..."
            if python3 -c "
import os
from sqlalchemy import create_engine
try:
    engine = create_engine('$DATABASE_URL')
    engine.connect()
    print('✅ Database connection successful')
except Exception as e:
    print(f'⚠️  Database connection failed: {e}')
    print('Please ensure PostgreSQL is running and credentials are correct')
" 2>/dev/null; then
                echo "🔄 Running database migrations..."
                alembic upgrade head
            fi
        fi
    fi
else
    echo "⚠️  PostgreSQL client not found. Please install PostgreSQL to use the database features."
fi

# Run code quality checks
echo "🔍 Running code quality checks..."
echo "Formatting code with black..."
black src/ tests/ || echo "⚠️  Black formatting had issues"

echo "Sorting imports with isort..."
isort src/ tests/ || echo "⚠️  isort had issues"

echo "Linting with flake8..."
flake8 src/ tests/ || echo "⚠️  Flake8 found some issues"

echo "Type checking with mypy..."
mypy src/ --ignore-missing-imports || echo "⚠️  MyPy found some issues"

# Run tests
echo "🧪 Running tests..."
pytest --cov=src --cov-report=term-missing || echo "⚠️  Some tests failed"

echo ""
echo "🎉 Development environment setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Ensure PostgreSQL is running"
echo "3. Run the application with: python -m src.main"
echo ""
echo "Development commands:"
echo "  make run          - Run the application"
echo "  make test         - Run tests"
echo "  make lint         - Run code quality checks"
echo "  make format       - Format code"
echo "  make clean        - Clean temporary files"
echo ""
