#!/bin/bash

# Docker-based GitLab to GitHub Migration Tool Setup Script
# This script sets up and runs the migration tool using Docker

set -e

echo "🐳 Setting up GitLab to GitHub Migration Tool (Docker)"
echo "===================================================="

# Check if Docker is installed
echo "📋 Checking Docker installation..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first:"
    echo "   https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is available
echo "📋 Checking Docker Compose..."
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not available. Please install Docker Compose:"
    echo "   https://docs.docker.com/compose/install/"
    exit 1
fi

# Determine which docker compose command to use
if command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE="docker-compose"
else
    DOCKER_COMPOSE="docker compose"
fi

echo "✅ Docker and Docker Compose are available"

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "⚙️  Creating configuration file..."
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo "📝 Please edit .env file with your actual configuration values"
    echo ""
    echo "⚠️  IMPORTANT: You must edit the .env file before proceeding!"
    echo "   Required values:"
    echo "   - GITLAB_URL (your GitLab instance URL)"
    echo "   - GITLAB_TOKEN (your GitLab personal access token)"
    echo "   - GITHUB_TOKEN (your GitHub personal access token)"
    echo "   - GITHUB_USERNAME (your GitHub username)"
    echo "   - GITLAB_USER_OR_GROUP (GitLab user/group to migrate from)"
    echo ""
    read -p "Press Enter after you've edited the .env file..."
else
    echo "⚙️  Configuration file .env already exists"
fi

# Create reports directory
mkdir -p reports

# Build the Docker image
echo "🔨 Building Docker image..."
$DOCKER_COMPOSE build || {
    echo "❌ Failed to build Docker image"
    exit 1
}

# Test the setup
echo "🧪 Testing the setup..."
$DOCKER_COMPOSE run --rm gitlab-migrator python test_dry_run.py || {
    echo "❌ Setup test failed"
    exit 1
}

echo ""
echo "✅ Docker setup completed successfully!"
echo ""
echo "🚀 Usage Options:"
echo ""
echo "1. Run a dry-run to preview the migration:"
echo "   $DOCKER_COMPOSE run --rm gitlab-migrator python migrate.py --dry-run"
echo ""
echo "2. Run the actual migration:"
echo "   $DOCKER_COMPOSE run --rm gitlab-migrator python migrate.py"
echo ""
echo "3. Run interactively for debugging:"
echo "   $DOCKER_COMPOSE run --rm gitlab-migrator bash"
echo ""
echo "4. Start a persistent container for multiple operations:"
echo "   $DOCKER_COMPOSE up -d"
echo "   $DOCKER_COMPOSE exec gitlab-migrator python migrate.py --dry-run"
echo "   $DOCKER_COMPOSE down"
echo ""
echo "📊 Migration reports will be saved in the './reports' directory"
echo "📚 For detailed instructions, see README.md"
