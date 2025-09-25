# 🏈 Football Tactical Analysis Platform - Backend Architecture

## 📁 Project Structure

```
turbo-umbrella/
├── nestjs/                    # NestJS API Gateway (TypeScript)
│   ├── src/
│   │   ├── modules/
│   │   │   ├── auth/          # Authentication & User Management
│   │   │   ├── teams/         # Team & Player Management
│   │   │   ├── analysis/      # Analysis Management
│   │   │   ├── websocket/     # Real-time Features
│   │   │   └── upload/        # File Upload Management
│   │   ├── common/
│   │   │   ├── entities/      # TypeORM Database Entities
│   │   │   ├── python-api/    # Python API Integration
│   │   │   └── utilities/     # Shared Utilities
│   │   └── config/            # Configuration Management
│   └── package.json
├── backend/                   # Python ML Services (FastAPI)
│   ├── api/
│   │   └── ml_routes.py       # ML Analysis Endpoints
│   ├── core/
│   │   ├── ml/
│   │   │   └── simple_analysis_service.py  # ML Analysis Service
│   │   ├── analysis/          # Analysis Modules (Future)
│   │   ├── detection/         # Object Detection (Future)
│   │   ├── tracking/          # Player Tracking (Future)
│   │   └── simulation/        # Simulation Engine (Future)
│   ├── database/
│   │   ├── models.py          # SQLAlchemy Models
│   │   └── database.py        # Database Connection
│   ├── config/
│   │   └── settings.py        # Configuration Settings
│   └── utils/
│       ├── helpers.py         # Utility Functions
│       └── constants.py       # Application Constants
└── docs/
    ├── COMPLETE_API_DOCUMENTATION.md
    └── BACKEND_ARCHITECTURE.md
```

## 🏗️ Architecture Overview

### **Hybrid Architecture Design**

The platform uses a **hybrid architecture** that separates concerns based on the type of processing:

#### **NestJS (TypeScript) - API Gateway & Business Logic**
- **Purpose**: User management, authentication, real-time features, API orchestration
- **Port**: 3000
- **Database**: PostgreSQL with TypeORM
- **Features**:
  - JWT Authentication & Authorization
  - User Profile Management
  - Team & Player Management
  - Real-time WebSocket connections
  - File upload handling
  - API rate limiting & security

#### **Python (FastAPI) - Machine Learning & Data Processing**
- **Purpose**: Video analysis, tactical insights, ML processing
- **Port**: 8000
- **Database**: PostgreSQL with SQLAlchemy
- **Features**:
  - Video analysis pipeline
  - Tactical insights generation
  - Performance predictions
  - Analysis comparisons
  - ML model management

## 🔄 Service Communication

### **API Gateway Pattern**
```
Frontend → NestJS (Port 3000) → Python ML (Port 8000)
                ↓
           PostgreSQL Database
```

### **Request Flow**
1. **Frontend** sends requests to NestJS API Gateway
2. **NestJS** handles authentication, validation, and business logic
3. **NestJS** forwards ML requests to Python services
4. **Python** processes ML tasks and returns results
5. **NestJS** aggregates responses and sends to frontend

## 🗄️ Database Design

### **Entity Relationships**
```
User (1) ←→ (1) UserPreferences
User (1) ←→ (1) UserSettings
User (1) ←→ (N) Team
User (1) ←→ (N) Analysis
Team (1) ←→ (N) Player
Team (1) ←→ (N) Analysis
Analysis (1) ←→ (N) AnalysisCollaborator
Analysis (1) ←→ (N) AnalysisComment
User (1) ←→ (N) Notification
```

### **Key Tables**
- **users**: User accounts and profiles
- **teams**: Football teams and metadata
- **players**: Player information and statistics
- **analyses**: Video analysis results and metadata
- **notifications**: User notifications and alerts

## 🚀 Getting Started

### **Prerequisites**
- Node.js 18+ and Yarn
- Python 3.8+
- PostgreSQL 13+
- Redis (optional, for caching)

### **Installation**

#### **NestJS Setup**
```bash
cd nestjs
yarn install
yarn build
yarn start:dev
```

#### **Python Setup**
```bash
cd backend
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

### **Environment Variables**
Create `.env` files in both `nestjs/` and `backend/` directories:

#### **NestJS (.env)**
```env
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USERNAME=postgres
DATABASE_PASSWORD=password
DATABASE_NAME=football_analysis
JWT_SECRET=your-secret-key
JWT_EXPIRES_IN=30m
REDIS_HOST=localhost
REDIS_PORT=6379
```

#### **Python (.env)**
```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/football_analysis
PYTHON_API_URL=http://localhost:8000
```

## 📡 API Endpoints

### **Authentication (NestJS)**
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `POST /api/auth/refresh` - Refresh token
- `GET /api/auth/profile` - Get user profile
- `PUT /api/auth/profile` - Update profile

### **Team Management (NestJS)**
- `GET /api/teams` - List teams
- `POST /api/teams` - Create team
- `GET /api/teams/{id}` - Get team details
- `PUT /api/teams/{id}` - Update team
- `DELETE /api/teams/{id}` - Delete team

### **ML Analysis (Python)**
- `POST /api/ml/analyze/video` - Start video analysis
- `GET /api/ml/analyze/{id}/status` - Get analysis status
- `GET /api/ml/analyze/{id}/results` - Get analysis results
- `POST /api/ml/compare/analyses` - Compare analyses
- `POST /api/ml/predict/performance` - Predict performance

## 🔧 Development

### **Code Organization**
- **Modular Design**: Each feature is in its own module
- **Dependency Injection**: Services are injected where needed
- **Type Safety**: Full TypeScript support in NestJS
- **Validation**: Request/response validation with DTOs

### **Testing Strategy**
- **Unit Tests**: Individual service testing
- **Integration Tests**: API endpoint testing
- **E2E Tests**: Full workflow testing

### **Deployment**
- **Docker**: Containerized deployment
- **Kubernetes**: Scalable container orchestration
- **CI/CD**: Automated testing and deployment

## 📊 Performance Considerations

### **Caching Strategy**
- **Redis**: Session storage and API response caching
- **Database**: Query result caching
- **CDN**: Static asset delivery

### **Scalability**
- **Horizontal Scaling**: Multiple service instances
- **Load Balancing**: Request distribution
- **Database Optimization**: Indexing and query optimization

## 🔒 Security

### **Authentication & Authorization**
- **JWT Tokens**: Stateless authentication
- **Role-based Access**: User permission levels
- **Rate Limiting**: API abuse prevention

### **Data Protection**
- **Input Validation**: Request sanitization
- **SQL Injection Prevention**: Parameterized queries
- **CORS Configuration**: Cross-origin request control

## 📈 Monitoring & Logging

### **Application Monitoring**
- **Health Checks**: Service status monitoring
- **Performance Metrics**: Response time tracking
- **Error Tracking**: Exception monitoring

### **Logging Strategy**
- **Structured Logging**: JSON formatted logs
- **Log Levels**: Debug, Info, Warn, Error
- **Centralized Logging**: Log aggregation and analysis

This architecture provides a solid foundation for the Football Tactical Analysis Platform, with clear separation of concerns and scalability in mind.
