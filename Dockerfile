FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY *.py ./
COPY README.md ./

# Create directories
RUN mkdir -p /app/temp_clones

# Make scripts executable
RUN chmod +x migrate.py test_dry_run.py

# Create non-root user for security
RUN useradd -m -u 1000 migrator && \
    chown -R migrator:migrator /app
USER migrator

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Default command
CMD ["python", "migrate.py", "--help"]
