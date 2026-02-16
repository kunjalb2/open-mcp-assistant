# Docker Deployment Guide - MCP Chat Application

Complete guide for deploying the MCP Chat Application using Docker, optimized for servers with 1GB RAM.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Quick Start](#quick-start)
3. [Configuration](#configuration)
4. [Building & Running](#building--running)
5. [1GB Server Optimization](#1gb-server-optimization)
6. [Troubleshooting](#troubleshooting)
7. [Production Tips](#production-tips)

---

## Prerequisites

- Docker 20.10+ or Docker Compose 2.0+
- OpenRouter API key
- 1GB RAM server (or more)
- At least 2GB disk space

---

## Quick Start

### Step 1: Clone and Configure

```bash
# Navigate to project directory
cd kunjal-mcp

# Copy environment file
cp .env.example .env

# Edit .env and add your OpenRouter API key
nano .env  # or your preferred editor
```

### Step 2: Build and Start Services

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode (background)
docker-compose up -d --build
```

### Step 3: Access the Application

- **Frontend**: http://localhost:8080
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# ============================================================
# REQUIRED: OpenRouter API Key
# ============================================================
OPENROUTER_API_KEY=sk-or-your-key-here

# ============================================================
# Frontend URL (for CORS)
# ============================================================
FRONTEND_URL=http://localhost:8080

# ============================================================
# Server Settings
# ============================================================
HOST=0.0.0.0
PORT=8000
RELOAD=false
```

---

## Building & Running

### Development Mode

```bash
# Build with caching
docker-compose build

# Start services
docker-compose up

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Mode

```bash
# Build and start in detached mode
docker-compose up -d --build

# View logs for a specific service
docker-compose logs -f backend
docker-compose logs -f frontend

# Restart services
docker-compose restart

# Stop all services
docker-compose down
```

### Individual Service Control

```bash
# Start only backend
docker-compose up -d backend

# Start only frontend
docker-compose up -d frontend

# Rebuild specific service
docker-compose up -d --build backend

# Scale backend (not recommended on 1GB)
docker-compose up -d --scale backend=2
```

---

## 1GB Server Optimization

### Memory Limits Configuration

The docker-compose.yml is pre-configured with resource limits:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1.0'       # 1 CPU core
          memory: 512M     # 512MB RAM
        reservations:
          cpus: '0.25'     # Reserve 0.25 CPU
          memory: 256M     # Reserve 256MB RAM

  frontend:
    deploy:
      resources:
        limits:
          cpus: '0.5'       # 0.5 CPU core
          memory: 256M     # 256MB RAM
        reservations:
          cpus: '0.1'      # Reserve 0.1 CPU
          memory: 128M     # Reserve 128MB RAM
```

### What This Means

| Resource | Backend | Frontend | Total |
|----------|---------|----------|-------|
| **Max RAM** | 512MB | 256MB | 768MB |
| **Reserved RAM** | 256MB | 128MB | 384MB |
| **Available for OS** | ~232MB | ~232MB | **~616MB free** |

### Backend Optimizations

1. **Alpine Linux Base**: Uses `python:3.12-alpine` (~50MB vs ~900MB for full image)

2. **Single Worker Process**:
   ```dockerfile
   CMD ["uvicorn", "--workers", "1"]
   ```

3. **Uvicorn Worker Class**: Uses sync worker (less overhead than async)

4. **Connection Limiting**:
   ```dockerfile
   --limit-concurrency 10  # Max 10 concurrent requests
   ```

5. **Keep-Alive Timeout**:
   ```dockerfile
   --timeout-keep-alive 5  # Shorter timeout
   ```

### Frontend Optimizations

1. **Alpine Linux Base**: Uses `node:20-alpine`

2. **Production Build**: Static files served with `serve` package

3. **No Build Tools**: Only runtime in final image

4. **Minimal Dependencies**: Production dependencies only

### Dockerfile Optimization Techniques Used

```
┌─────────────────────────────────────────────────────────────┐
│                    BUILD PROCESS                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Builder Stage (large, includes build tools)             │ │
│  │  • Python: Full + GCC                                  │ │
│  │  • Node: Full with dev dependencies                   │ │
│  │  • Install all build requirements                    │ │
│  └─────────────────────────────────────────────────────────┘ │
│                          │                                    │
│                          ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Copy ONLY necessary files to runtime stage              │ │
│  │  • Python: site-packages only                          │ │
│  │  • Node: Built static files only                       │ │
│  └─────────────────────────────────────────────────────────┘ │
│                          │                                    │
│                          ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Runtime Stage (minimal, production-ready)              │ │
│  │  • Python: Alpine (~50MB)                             │ │
│  │  • Node: Alpine (~80MB with serve)                      │ │
│  │  • No build tools, no dev dependencies                 │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Troubleshooting

### Issue: "Cannot connect to backend"

**Symptoms:**
- Frontend shows connection errors
- Frontend health check fails

**Solutions:**

1. **Check if backend is running:**
   ```bash
   docker-compose ps
   ```

2. **Check backend logs:**
   ```bash
   docker-compose logs backend
   ```

3. **Test backend health:**
   ```bash
   curl http://localhost:8000/health
   ```

4. **Verify environment variables:**
   ```bash
   docker-compose exec backend env | grep OPENROUTER
   ```

### Issue: "Out of memory"

**Symptoms:**
- Container restarts repeatedly
- OOMKilled messages in logs

**Solutions:**

1. **Check memory usage:**
   ```bash
   docker stats
   ```

2. **Reduce memory limits in docker-compose.yml:**
   ```yaml
   deploy:
     resources:
       limits:
         memory: 256M  # Reduce from 512M
   ```

3. **Disable unnecessary services:**
   ```bash
   docker-compose down  # Stop everything
   docker-compose up -d backend  # Start only backend
   ```

### Issue: "Build fails"

**Symptoms:**
- Docker build errors
- Module not found errors

**Solutions:**

1. **Clean build cache:**
   ```bash
   docker-compose build --no-cache
   ```

2. **Remove old images:**
   ```bash
   docker-compose down
   docker system prune -a
   docker-compose up --build
   ```

3. **Check Docker disk space:**
   ```bash
   docker system df
   ```

### Issue: "Port already in use"

**Symptoms:**
- "Port 8000 already allocated"
- "Port 8080 already allocated"

**Solutions:**

1. **Find what's using the port:**
   ```bash
   # On Linux/Mac
   lsof -i :8000
   lsof -i :8080

   # Or
   netstat -tulpn | grep 8000
   ```

2. **Stop the conflicting service or change ports in docker-compose.yml**

---

## Production Tips

### 1. Use Docker Volumes for Data Persistence

```yaml
services:
  backend:
    volumes:
      - ./logs:/app/logs  # Persist logs
```

### 2. Enable Log Rotation

```yaml
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"   # Max 10MB per log file
        max-file: "3"     # Keep 3 log files
```

### 3. Use Reverse Proxy (nginx)

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - frontend
      - backend
```

### 4. Monitor Container Health

```bash
# Watch resource usage
docker stats

# Watch logs
docker-compose logs -f

# Health check
curl http://localhost:8000/health
curl http://localhost:8080/
```

### 5. Automatic Restarts

The `restart: unless-stopped` policy ensures containers restart on failure.

### 6. Useful Docker Commands

```bash
# View running containers
docker ps

# View all containers (including stopped)
docker ps -a

# Execute command in container
docker-compose exec backend bash
docker-compose exec frontend sh

# View container logs
docker-compose logs -f backend

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Rebuild and restart
docker-compose up -d --build

# Scale service (not recommended on 1GB)
docker-compose up -d --scale backend=2

# Prune unused resources
docker system prune -a

# View disk usage
docker system df
```

---

## Performance Tuning for 1GB Server

### Current Configuration

```
Backend: 512MB max, 256MB reserved
Frontend: 256MB max, 128MB reserved
OS + Overhead: ~232MB available
```

### If You Need More Memory

Option 1: **Reduce backend memory to 256MB**
```yaml
backend:
  deploy:
    resources:
      limits:
        memory: 256M
```

Option 2: **Reduce frontend memory to 128MB**
```yaml
frontend:
  deploy:
    resources:
      limits:
        memory: 128M
```

Option 3: **Run frontend only, use external OpenRouter**

---

## Security Best Practices

### 1. Never Commit .env File

The `.env` file is in `.gitignore` for a reason. Never commit API keys!

### 2. Use Secrets in Production

```yaml
services:
  backend:
    secrets:
      - openrouter_api_key
```

### 3. Run as Non-Root User

Both Dockerfiles create non-root users for security.

### 4. Keep Images Updated

```bash
docker-compose pull
docker-compose up -d --build
```

---

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                         Docker Host                               │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                   Docker Network (mcp-network)                │ │
│  │                                                              │  │
│  │  ┌────────────────────┐  ┌──────────────────────┐         │  │
│  │  │                     │  │                      │         │  │
│  │  │   Backend Container │  │   Frontend Container  │         │  │
│  │  │                     │  │                      │         │  │
│  │  │   • Python 3.12      │  │   • Node 20          │         │  │
│  │  │   • FastAPI          │  │   • React + Vite      │         │  │
│  │  │   • Port: 8000        │  │   • Port: 8080        │         │  │
│  │  │   • RAM: 512MB max   │  │   • RAM: 256MB max   │         │  │
│  │  │   • CPU: 1 core       │  │   • CPU: 0.5 core     │         │  │
│  │  │                     │  │                      │         │  │
│  │  └────────────────────┘  └──────────────────────┘         │  │
│  │         │                                      │           │  │
│  │         │                                      ▼           │  │
│  │         │                        ┌──────────────────────┐    │  │
│  │         │                        │                      │    │  │
│  │         └──────────────────────▶│   Host: 0.0.0.0:8000 │    │  │
│  │                                    │   Host: 0.0.0.0:8080 │    │  │
│  │                                    ▼                      ▼    │  │
│  │                         ┌────────────────────────────────┐  │  │
│  │                         │   External Access              │  │  │
│  │                         │                                │  │  │
│  │  │    Backend: http://your-ip:8000/api/*    │  │  │
│  │  │    Frontend: http://your-ip:8080/         │  │  │
│  │  │    Docs: http://your-ip:8000/docs          │  │  │
│  │  │    Health: http://your-ip:8000/health      │  │  │
│  │   └────────────────────────────────────────────┘  │  │
│  │                                                              │  │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Quick Reference

### Essential Commands

```bash
# Build and start
docker-compose up --build

# Start in background
docker-compose up -d

# Stop all
docker-compose down

# View logs
docker-compose logs -f

# Restart services
docker-compose restart

# Rebuild specific service
docker-compose up -d --build backend

# Check health
curl http://localhost:8000/health
curl http://localhost:8080/

# Execute in container
docker-compose exec backend bash
docker-compose exec frontend sh

# View resource usage
docker stats
```

### File Structure

```
kunjal-mcp/
├── docker-compose.yml          # Orchestrates services
├── .env                        # Environment variables
├── .env.example               # Example environment file
├── backend/
│   ├── Dockerfile             # Backend container definition
│   ├── .dockerignore         # Exclude from build context
│   └── app/                  # Application code
└── frontend/
    ├── Dockerfile            # Frontend container definition
    ├── .dockerignore          # Exclude from build context
    └── src/                   # Application code
```
