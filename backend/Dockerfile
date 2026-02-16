# ============================================================
# MCP Chat Backend - Production Dockerfile
# Optimized for 1GB RAM servers
# ============================================================

# Stage 1: Builder - Install dependencies
FROM python:3.12-slim AS builder

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements first (better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# ============================================================
# Stage 2: Runtime - Minimal production image
FROM python:3.12-alpine AS runtime

# Install runtime dependencies
RUN apk add --no-cache libstdc++

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/home/appuser/.local/bin:${PATH}"

# Create non-root user for security
RUN addgroup -S appgroup && adduser -S appuser -G appgroup

# Set work directory
WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages

# Copy application code
COPY --chown=appuser:appgroup ./app ./app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()"

# Run with production settings (optimized for 1GB RAM)
# --workers 1: Only one worker to save memory
# --worker-class uvicorn.workers.UvicornWorker: Use sync worker (less overhead)
# --loop uvloop: Use uvloop for better performance
# --limit-concurrency: Limit concurrent requests
# --timeout-keep-alive: Keep connections alive efficiently
CMD ["uvicorn", \
     "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--loop", "auto", \
     "--limit-concurrency", "10", \
     "--timeout-keep-alive", "5", \
     "--log-level", "info"]
