#!/bin/bash
# Quick run script for AI Agent Job Hunt

echo "Starting AI Agent Job Hunt..."
echo ""

# Check if .venv exists
if [ ! -d ".venv" ]; then
    echo "Error: Virtual environment not found. Run ./setup.sh first."
    exit 1
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Error: .env file not found. Please copy .env.example to .env and configure it."
    exit 1
fi

# Activate virtual environment and run
echo "Starting web server..."
echo "Access the application at: http://localhost:5555"
echo ""
source .venv/bin/activate
python -m src.web.app
