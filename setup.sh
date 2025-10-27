#!/bin/bash
# Setup script for AI Agent Job Hunt using uv

set -e

echo "=========================================="
echo "AI Agent Job Hunt - Setup Script"
echo "=========================================="
echo ""

# Check if uv is installed
echo "1. Checking uv installation..."
if ! command -v uv &> /dev/null; then
    echo "   uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    echo "   uv installed successfully"
    echo "   Please restart your terminal and run this script again"
    exit 0
else
    uv_version=$(uv --version)
    echo "   Found $uv_version"
fi

# Check Python version
echo ""
echo "2. Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Found Python $python_version"

# Create virtual environment using uv
echo ""
echo "3. Creating virtual environment..."
if [ ! -d ".venv" ]; then
    uv venv
    echo "   Virtual environment created"
else
    echo "   Virtual environment already exists"
fi

# Install dependencies using uv pip
echo ""
echo "4. Installing dependencies..."
uv pip install -r requirements.txt
echo "   Dependencies installed"

# Install Playwright browsers
echo ""
echo "5. Installing Playwright browsers..."
source .venv/bin/activate
playwright install chromium
deactivate
echo "   Playwright browsers installed"

# Create .env if not exists
echo ""
echo "6. Setting up configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "   Created .env file (please edit with your credentials)"
else
    echo "   .env file already exists"
fi

# Create data directories
echo ""
echo "7. Creating data directories..."
mkdir -p data/resumes data/profiles data/jobs
echo "   Data directories created"

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file with your credentials:"
echo "   - Add your LLM API key (DeepSeek/OpenAI/Qwen)"
echo "   - Add your LinkedIn cookie (li_at value)"
echo ""
echo "2. Start the web interface:"
echo "   ./run.sh"
echo ""
echo "3. Open browser to:"
echo "   http://localhost:5555"
echo ""
echo "For more information, see:"
echo "   - README.md"
echo "   - docs/QUICKSTART.md"
echo ""
