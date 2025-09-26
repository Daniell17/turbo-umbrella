# 🏗️ Hybrid Python/NestJS Architecture

This document explains the hybrid architecture implementation for the Football Tactical Analysis System, combining the power of Python for ML/AI processing with NestJS for modern web API management.

## 🎯 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND APPLICATIONS                        │
│              (React, Vue, Angular, Mobile Apps)                │
└─────────────────────┬───────────────────────────────────────────┘
                      │ HTTP/WebSocket
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    NESTJS API GATEWAY                           │
│  • Authentication & Authorization                               │
│  • Request Routing & Orchestration                             │
│  • Real-time Communication (WebSocket)                         │
│  • Caching & Rate Limiting                                     │
│  • File Upload Management                                      │
│  • API Documentation (Swagger)                                 │
└─────────────────────┬───────────────────────────────────────────┘
                      │ HTTP
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PYTHON ML API                                │
│  • Computer Vision (OpenCV, YOLO)                              │
│  • Machine Learning (scikit-learn)                             │
│  • Video Processing & Analysis                                 │
│  • Tactical DNA Analysis                                       │
│  • Simulation Engine                                           │
│  • Heavy Computational Tasks                                   │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SHARED STORAGE                               │
│  • Redis (Caching, Message Queues)                             │
│  • File System (Videos, Results)                               │
│  • Database (Future: PostgreSQL)                               │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 Service Communication Flow

### 1. Video Analysis Flow
```
Frontend → NestJS → Python API → Redis → NestJS → Frontend (WebSocket)
```

1. **Frontend** uploads video to NestJS Gateway
2. **NestJS** validates file and forwards to Python API
3. **Python API** processes video using ML models
4. **NestJS** monitors progress via WebSocket
5. **Results** are cached in Redis and returned to Frontend

### 2. Real-time Updates
```
Python API → Redis Pub/Sub → NestJS → WebSocket → Frontend
```

1. **Python API** publishes progress updates to Redis
2. **NestJS** subscribes to Redis channels
3. **WebSocket** broadcasts updates to connected clients

## 📁 Project Structure

```
turbo-umbrella/
├── api/                          # Python FastAPI Backend
│   ├── main.py                   # Main FastAPI app
│   ├── models.py                 # Pydantic models
│   ├── advanced_routes.py        # Advanced analysis endpoints
│   ├── dna_routes.py             # Tactical DNA endpoints
│   └── simulation_routes.py      # Simulation endpoints
├── src/                          # Python ML/AI modules
│   ├── detection/                # Computer vision
│   ├── tracking/                 # Player tracking
│   ├── analysis/                 # Tactical analysis
│   ├── ml/                       # Machine learning
│   └── simulation/               # Simulation engine
├── nestjs/                       # NestJS API Gateway
│   ├── src/
│   │   ├── modules/              # Feature modules
│   │   │   ├── analysis/         # Video analysis gateway
│   │   │   ├── dna/              # DNA analysis gateway
│   │   │   ├── simulation/       # Simulation gateway
│   │   │   ├── auth/             # Authentication
│   │   │   ├── websocket/        # Real-time communication
│   │   │   └── upload/           # File upload handling
│   │   ├── common/               # Shared services
│   │   │   ├── python-api/       # Python API client
│   │   │   ├── redis/            # Redis service
│   │   │   └── logger/           # Logging service
│   │   └── config/               # Configuration
│   ├── package.json
│   └── docker-compose.yml
├── uploads/                      # Shared file storage
├── results/                      # Analysis results
├── start-hybrid.sh              # Startup script
└── HYBRID_ARCHITECTURE.md       # This file
```

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- Node.js 18+
- Redis server
- Git

### Quick Start
```bash
# Clone the repository
git clone <repository-url>
cd turbo-umbrella

# Start the hybrid system
./start-hybrid.sh
```

### Manual Setup

1. **Start Redis**:
   ```bash
   redis-server
   ```

2. **Start Python API**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn api.main:app --reload --port 8000
   ```

3. **Start NestJS Gateway**:
   ```bash
   cd nestjs
   yarn install
   yarn start:dev
   ```

## 🔧 Configuration

### Environment Variables

**NestJS (.env)**:
```env
NODE_ENV=development
PORT=3000
PYTHON_API_URL=http://localhost:8000
REDIS_HOST=localhost
REDIS_PORT=6379
JWT_SECRET=your-secret-key
```

**Python API**:
```env
# No additional env vars needed for basic setup
# Redis connection handled by NestJS
```

## 📡 API Endpoints

### NestJS Gateway (Port 3000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/analysis/upload` | POST | Upload video for analysis |
| `/api/v1/analysis/:id/status` | GET | Get analysis status |
| `/api/v1/analysis/:id/results` | GET | Get analysis results |
| `/api/v1/dna/team/:id/analyze` | POST | Start DNA analysis |
| `/api/v1/simulation/start` | POST | Start simulation |
| `/api/v1/auth/login` | POST | User authentication |
| `/api/docs` | GET | Swagger documentation |

### Python API (Port 8000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/analyze-video` | POST | Process video analysis |
| `/analysis/:id/status` | GET | Analysis status |
| `/dna/team/:id/analyze-dna` | POST | DNA analysis |
| `/simulation/start` | POST | Start simulation |
| `/docs` | GET | FastAPI documentation |

## 🔄 WebSocket Events

### Analysis Events
- `analysis-started` - Analysis has begun
- `analysis-progress` - Progress update (0-100%)
- `analysis-completed` - Analysis finished
- `analysis-error` - Error occurred

### DNA Events
- `dna-analysis-started` - DNA analysis begun
- `dna-analysis-completed` - DNA analysis finished

### Simulation Events
- `simulation-started` - Simulation begun
- `simulation-progress` - Simulation progress
- `simulation-completed` - Simulation finished

## 🔐 Authentication Flow

```
1. Frontend → POST /api/v1/auth/login
2. NestJS → Validates credentials
3. NestJS → Returns JWT token
4. Frontend → Includes JWT in subsequent requests
5. NestJS → Validates JWT for protected routes
6. NestJS → Forwards requests to Python API (if needed)
```

## 📊 Data Flow Examples

### Video Analysis Request
```javascript
// 1. Frontend uploads video
const formData = new FormData();
formData.append('video', videoFile);

const response = await fetch('/api/v1/analysis/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});

const { analysis_id } = await response.json();

// 2. Connect to WebSocket for real-time updates
const socket = io('http://localhost:3000/analysis');
socket.emit('join-analysis', { analysisId: analysis_id });

socket.on('analysis-progress', (data) => {
  console.log(`Progress: ${data.progress}%`);
});

socket.on('analysis-completed', (data) => {
  console.log('Analysis completed!');
  // Fetch results
  const results = await fetch(`/api/v1/analysis/${analysis_id}/results`);
});
```

### DNA Analysis Request
```javascript
// 1. Start DNA analysis
const response = await fetch(`/api/v1/dna/team/${teamId}/analyze`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({
    match_history: matchData
  })
});

// 2. Monitor progress via WebSocket
socket.emit('join-analysis', { analysisId: 'dna-' + teamId });
socket.on('dna-analysis-completed', (data) => {
  // Fetch DNA results
  const dnaResults = await fetch(`/api/v1/dna/team/${teamId}/dna`);
});
```

## 🛠️ Development Workflow

### Adding New Features

1. **Backend Logic (Python)**:
   - Add new endpoints in `api/` directory
   - Implement ML/AI logic in `src/` modules
   - Update models in `api/models.py`

2. **API Gateway (NestJS)**:
   - Create new module in `nestjs/src/modules/`
   - Add service to communicate with Python API
   - Update WebSocket events if needed
   - Add Swagger documentation

3. **Frontend Integration**:
   - Use NestJS endpoints for all API calls
   - Implement WebSocket listeners for real-time updates
   - Handle authentication tokens

### Testing

```bash
# Test Python API
curl http://localhost:8000/health

# Test NestJS Gateway
curl http://localhost:3000/health

# Test WebSocket connection
# Use a WebSocket client to connect to ws://localhost:3000/analysis
```

## 🚀 Deployment

### Docker Compose
```bash
cd nestjs
docker-compose up -d
```

### Production Deployment
1. Set up reverse proxy (nginx)
2. Configure SSL certificates
3. Set production environment variables
4. Use process managers (PM2 for Node.js, systemd for Python)
5. Set up monitoring and logging

## 🔍 Monitoring & Debugging

### Health Checks
- **NestJS**: `GET /health`
- **Python API**: `GET /health`
- **Redis**: `redis-cli ping`

### Logs
- **NestJS**: Console output or log files
- **Python API**: Console output or log files
- **Redis**: `redis-cli monitor`

### Common Issues

1. **Port Conflicts**: Ensure ports 3000, 8000, 6379 are available
2. **Redis Connection**: Verify Redis is running and accessible
3. **Python Dependencies**: Check all packages are installed
4. **File Permissions**: Ensure upload directories are writable

## 🎯 Benefits of Hybrid Architecture

### ✅ Advantages
- **Best of Both Worlds**: Python for ML, Node.js for web APIs
- **Scalability**: Scale services independently
- **Performance**: Optimized for each use case
- **Development Speed**: Use familiar tools for each layer
- **Real-time Features**: WebSocket support for live updates
- **Modern API**: Swagger docs, validation, authentication

### ⚠️ Considerations
- **Complexity**: More moving parts to manage
- **Network Latency**: Communication between services
- **Deployment**: Multiple services to deploy
- **Debugging**: Distributed system debugging

## 🔮 Future Enhancements

1. **Database Integration**: Add PostgreSQL for persistent storage
2. **Message Queues**: Implement proper async processing
3. **Microservices**: Split into more specialized services
4. **Container Orchestration**: Use Kubernetes for scaling
5. **API Versioning**: Implement proper API versioning
6. **Caching Strategy**: Advanced Redis caching patterns
7. **Monitoring**: Add Prometheus/Grafana monitoring
8. **CI/CD**: Automated testing and deployment

---

This hybrid architecture provides a solid foundation for building a scalable, modern football analysis platform that leverages the strengths of both Python and Node.js ecosystems.
