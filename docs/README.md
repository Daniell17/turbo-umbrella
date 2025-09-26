# 🏗️ Football Tactical Analysis System

## Overview
This is a **hybrid Python/NestJS system** that provides comprehensive tactical analysis for football matches. The system combines Python for backend processing with NestJS for modern web API management.

## 🎯 Architecture
```
Frontend → NestJS API (3000) → Python API (8000) → PostgreSQL Database
```

- **Python Backend**: FastAPI-based API with database integration
- **NestJS API**: Modern API gateway with authentication and team management
- **PostgreSQL**: Shared database for both Python and NestJS
- **Environment Configuration**: All settings managed through environment variables

## 🚀 Features

### Core Features
- **User Authentication**: JWT-based user management
- **Team Management**: Team creation and management
- **Database Integration**: Shared PostgreSQL database
- **API Documentation**: Swagger docs for both APIs
- **Environment Configuration**: Flexible configuration management

### Technical Features
- **Prisma ORM**: Modern database access for NestJS
- **SQLAlchemy**: Database ORM for Python
- **Docker Support**: Containerized deployment
- **Health Checks**: System monitoring endpoints

## 🛠️ Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- PostgreSQL database

### Setup
```bash
# 1. Clone the repository
git clone <repository-url>
cd turbo-umbrella

# 2. Set up environment variables
cp env.example .env
cp nestjs/env.example nestjs/.env
# Edit .env files with your database credentials

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Initialize database
python init_database.py

# 5. Start Python API
python -m uvicorn backend.api.main:app --reload --port 8000

# 6. Start NestJS API (in another terminal)
cd nestjs
npm install
npm run start:dev
```

## 🌐 Access URLs

- **NestJS API**: http://localhost:3000
- **NestJS API Docs**: http://localhost:3000/api/docs
- **Python API**: http://localhost:8000
- **Python API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:3000/health

## 📡 API Examples

### Health Check
```bash
curl http://localhost:8000/health
curl http://localhost:3000/health
```

### Database Test
```bash
python test_database.py
```

## 📁 Project Structure

```
turbo-umbrella/
├── backend/                # Python FastAPI Backend
│   ├── api/               # API routes and models
│   ├── config/            # Configuration management
│   ├── database/          # Database models and connection
│   └── core/              # Core business logic
├── nestjs/                # NestJS API Gateway
│   ├── src/               # Source code
│   │   ├── modules/       # Feature modules
│   │   ├── common/        # Shared utilities
│   │   └── config/        # Configuration
│   └── prisma/            # Database schema
├── docs/                  # Documentation
├── .env                   # Environment variables
├── docker-compose.yml     # Docker configuration
└── requirements.txt       # Python dependencies
```

## 🔧 Development

### Adding New Features

1. **Python Backend**: Add API endpoints in `backend/api/` and models in `backend/database/`
2. **NestJS API**: Create modules in `nestjs/src/modules/`
3. **Database**: Update Prisma schema and SQLAlchemy models

### Testing
```bash
# Test Python API
curl http://localhost:8000/health

# Test NestJS API
curl http://localhost:3000/health

# Test database connection
python test_database.py
```

## 🚀 Deployment

### Docker Compose
```bash
docker-compose up -d
```

### Production
- Set up reverse proxy (nginx)
- Configure SSL certificates
- Use process managers (PM2, systemd)
- Set up monitoring and logging

## 📚 Documentation

- **[Database Setup](DATABASE.md)**: Database configuration guide
- **[Backend Architecture](BACKEND_ARCHITECTURE.md)**: Technical architecture documentation

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
- Check the API documentation at `/api/docs`
- Review the architecture guide in `HYBRID_ARCHITECTURE.md`
- Ensure all services are running (Python API, NestJS, Redis)
- Check the logs for error details

---

**Built with ❤️ for the football community** ⚽🚀
