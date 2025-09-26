# Database Configuration

## Overview
This project uses PostgreSQL as the primary database with both Python (SQLAlchemy) and NestJS (Prisma) connecting to the same database.

## Configuration

### Environment Variables
All configuration is now managed through environment variables. Copy `env.example` to `.env` and update the values:

```bash
# Copy the example file
cp env.example .env

# Edit the .env file with your actual values
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=football_analysis
DATABASE_USER=postgres
DATABASE_PASSWORD=your_actual_password
DATABASE_URL=postgresql://postgres:your_actual_password@localhost:5432/football_analysis
```

**Required Environment Variables:**
- `DATABASE_HOST` - Database host (required)
- `DATABASE_NAME` - Database name (required)
- `DATABASE_USER` - Database user (required)
- `DATABASE_PASSWORD` - Database password (required)
- `DATABASE_PORT` - Database port (optional, defaults to 5432)
- `DATABASE_URL` - Full database URL (optional, will be constructed if not provided)

### Python Backend (SQLAlchemy)
- Configuration: `backend/config/database.py`
- Connection: `backend/database/database.py`
- Models: `backend/database/models.py`

### NestJS Frontend (Prisma)
- Configuration: `nestjs/src/config/configuration.ts`
- Schema: `nestjs/prisma/schema.prisma`
- Service: `nestjs/src/common/prisma/prisma.service.ts`
- Environment: Copy `nestjs/env.example` to `nestjs/.env`

## Setup

### 1. Install PostgreSQL
```bash
# Windows: Download from https://www.postgresql.org/download/windows/
# Set password to "daniell" during installation
```

### 2. Create Database
```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE football_analysis;
```

### 3. Initialize Tables
```bash
# Python backend
python init_database.py

# NestJS frontend
cd nestjs
npx prisma db push
```

## Testing

### Test Database Connection
```bash
python test_database.py
```

### Test Applications
```bash
# Python API
python -m uvicorn backend.api.main:app --reload --port 8000

# NestJS API
cd nestjs && npm run start:dev
```

## Architecture

```
┌─────────────────┐    ┌─────────────────┐
│   Python API    │    │  NestJS Gateway │
│   (SQLAlchemy)  │    │    (Prisma)     │
└─────────┬───────┘    └─────────┬───────┘
          │                      │
          └──────────┬───────────┘
                     │
            ┌────────▼────────┐
            │  PostgreSQL DB  │
            │  (Shared)       │
            └─────────────────┘
```

## File Structure

```
backend/
├── config/
│   └── database.py          # Database configuration
├── database/
│   ├── database.py          # Connection management
│   └── models.py            # SQLAlchemy models

nestjs/
├── prisma/
│   └── schema.prisma        # Prisma schema
├── src/
│   ├── config/
│   │   └── configuration.ts # NestJS config
│   └── common/
│       └── prisma/
│           ├── prisma.module.ts
│           └── prisma.service.ts

docs/
└── DATABASE.md              # This file
```

## Troubleshooting

### Connection Issues
1. Check PostgreSQL is running: `netstat -an | grep 5432`
2. Verify credentials in configuration files
3. Test connection: `python test_database.py`

### Schema Sync Issues
1. Regenerate Prisma client: `npx prisma generate`
2. Push schema changes: `npx prisma db push`
3. Reset database: `npx prisma db push --force-reset`

### Performance
- Connection pooling is configured for both applications
- Use transactions for complex operations
- Monitor connection usage in production
