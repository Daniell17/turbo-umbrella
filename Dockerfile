# Multi-service Dockerfile for Football Tactical Analysis Platform
# This file is located at the root of the monorepo.
# Use --build-arg SERVICE=<service_name> to choose which service to build.
# Supported values: api-gateway, ml-core

ARG SERVICE=api-gateway

# --- Environment for API Gateway (NestJS) ---
FROM node:18-alpine AS build-api-gateway
WORKDIR /app
# Copy shared configuration if any
# Copy gateway specific files
COPY apps/api-gateway/nestjs/package*.json ./
COPY apps/api-gateway/nestjs/prisma ./prisma/
RUN npm install
# Copy the rest of the gateway code
COPY apps/api-gateway/nestjs/ .
RUN npx prisma generate
RUN npm run build

FROM node:18-alpine AS api-gateway
WORKDIR /app
# Install only production dependencies
COPY apps/api-gateway/nestjs/package*.json ./
COPY apps/api-gateway/nestjs/prisma ./prisma/
RUN npm install --omit=dev
# Copy built assets
COPY --from=build-api-gateway /app/dist ./dist
COPY --from=build-api-gateway /app/node_modules/.prisma ./node_modules/.prisma
# Expose default port (overridden by PORT env var)
EXPOSE 3000
# Use shell form to allow variable expansion for $PORT if needed, 
# though NestJS usually picks up PORT env var automatically.
CMD ["sh", "-c", "npx prisma db push --skip-generate && npm run start:prod"]

# --- Environment for ML Core (Python FastAPI) ---
FROM python:3.10-slim AS ml-core
WORKDIR /app
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*
# Copy requirements first for better caching
COPY apps/ml-core/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Copy application code and models
COPY apps/ml-core/backend ./backend
COPY models ./models
RUN mkdir -p uploads results data
# Expose default port
EXPOSE 8000
# Use shell form to allow Render's $PORT variable to override the port
CMD uvicorn backend.api.main:app --host 0.0.0.0 --port ${PORT:-8000}

# --- Final image selection ---
FROM ${SERVICE} AS final
