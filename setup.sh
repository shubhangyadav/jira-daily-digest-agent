#!/bin/bash
# Quick setup script for Jira Daily Digest Agent

set -e  # Exit on error

echo "🔧 Jira Daily Digest Agent - Setup"
echo "===================================="
echo ""

# Check Python version
echo "[1/5] Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.10+ first."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Python 3.10+ required (you have $PYTHON_VERSION)"
    exit 1
fi

echo "✅ Python $PYTHON_VERSION found"
echo ""

# Install dependencies
echo "[2/5] Installing dependencies..."
pip3 install -q -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Setup .env
echo "[3/5] Setting up configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo "⚠️  IMPORTANT: Edit .env and fill in your credentials!"
else
    echo "⚠️  .env already exists, skipping copy"
fi
echo ""

# Make script executable
echo "[4/5] Making scripts executable..."
chmod +x jira_agent.py
echo "✅ Scripts are now executable"
echo ""

# Test configuration
echo "[5/5] Testing configuration..."
if grep -q "your_jira_api_token_here" .env; then
    echo "⚠️  .env still contains placeholder values"
    echo "   Please edit .env before running the agent"
else
    echo "✅ .env appears to be configured"
fi
echo ""

echo "===================================="
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your credentials:"
echo "     nano .env"
echo ""
echo "  2. Test the agent (dry run):"
echo "     python3 jira_agent.py --dry-run"
echo ""
echo "  3. Send a real digest:"
echo "     python3 jira_agent.py"
echo ""
echo "  4. Schedule with cron (see crontab.example):"
echo "     crontab -e"
echo ""
echo "See README.md for detailed setup instructions."
echo "===================================="
