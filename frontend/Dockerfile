# ============================================================
# MCP Chat Frontend - Production Dockerfile
# Optimized for 1GB RAM servers
# ============================================================

# Stage 1: Builder - Build React app
FROM node:20-alpine AS builder

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production --silent

# Copy source code
COPY . .

# Build the application
RUN npm run build

# Verify build output
RUN ls -la dist/

# ============================================================
# Stage 2: Production - Minimal web server
FROM node:20-alpine AS production

# Install serve for static file serving
RUN npm install -g serve

# Set working directory
WORKDIR /app

# Copy built files from builder
COPY --from=builder --chown=node:node /app/dist ./dist

# Set environment to production
ENV NODE_ENV=production

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:8080/ || exit 1

# Serve the application
# -s: Single mode (no directory listing)
# -l: Listen on port
# -p: Port to use
CMD ["serve", "-s", "-l", "8080", "dist"]
