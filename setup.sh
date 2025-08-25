#!/bin/bash

# GitLab to GitHub Migration Tool Setup Script
# This script helps set up the migration tool with all dependencies

set -e

echo "🚀 Setting up GitLab to GitHub Migration Tool"
echo "=============================================="

# Check Python version
echo "📋 Checking Python version..."
python3 --version || {
    echo "❌ Python 3 is required but not found. Please install Python 3.8 or higher."
    exit 1
}

# Check Git
echo "📋 Checking Git installation..."
git --version || {
    echo "❌ Git is required but not found. Please install Git."
    exit 1
}

# Install dependencies
echo "📦 Installing Python dependencies..."
pip3 install -r requirements.txt || {
    echo "❌ Failed to install dependencies. You may need to install pip or use a virtual environment."
    exit 1
}

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "⚙️  Creating configuration file..."
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo "📝 Please edit .env file with your actual configuration values"
else
    echo "⚙️  Configuration file .env already exists"
fi

# Make scripts executable
chmod +x migrate.py
chmod +x test_dry_run.py

# Run test
echo "🧪 Running basic functionality test..."
python3 test_dry_run.py || {
    echo "❌ Basic functionality test failed"
    exit 1
}

echo ""
echo "✅ Setup completed successfully!"
echo ""
echo "Next steps:"
echo "1. Edit the .env file with your GitLab and GitHub credentials:"
echo "   nano .env"
echo ""
echo "2. Test your configuration with a dry run:"
echo "   python3 migrate.py --dry-run"
echo ""
echo "3. When ready, run the actual migration:"
echo "   python3 migrate.py"
echo ""
echo "📚 For detailed instructions, see README.md"
echo "🆘 For help: python3 migrate.py --help"
