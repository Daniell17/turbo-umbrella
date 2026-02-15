# Football Tactical Analysis Gateway (NestJS)

This is the NestJS API Gateway for the Football Tactical Analysis System. It serves as the main entry point for frontend applications and provides real-time communication, authentication, and orchestration between different services.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   NestJS API    │
│   (React/Vue)   │◄──►│   Gateway       │
│   Port: 3000    │    │   Port: 3000    │
└─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │  Python ML API  │
                       │  (FastAPI)      │
                       │  Port: 8000     │
                       └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │     Redis       │
                       │  (Cache/Queue)  │
                       │  Port: 6379     │
                       └─────────────────┘
```

## 🚀 Features

- **API Gateway**: Centralized entry point for all API requests
- **Real-time Communication**: WebSocket support for live updates
- **Authentication & Authorization**: JWT-based auth system
- **File Upload**: Handle video uploads and file management
- **Caching**: Redis-based caching for improved performance
- **Rate Limiting**: Protect APIs from abuse
- **Swagger Documentation**: Auto-generated API docs
- **Health Monitoring**: Service health checks and monitoring

## 📋 Prerequisites

- Node.js (v18 or higher)
- yarn (recommended) or npm
- Redis server
- Python API running on port 8000

## 🛠️ Installation

1. **Install dependencies**:
   ```bash
   cd nestjs
   yarn install
   ```

2. **Environment setup**:
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Start Redis** (if not already running):
   ```bash
   # On macOS with Homebrew
   brew services start redis
   
   # On Ubuntu/Debian
   sudo systemctl start redis
   
   # Using Docker
   docker run -d -p 6379:6379 redis:alpine
   ```

## 🚀 Running the Application

### Development Mode
```bash
yarn start:dev
```

### Production Mode
```bash
yarn build
yarn start:prod
```

### Docker (Optional)
```bash
docker build -t football-analysis-gateway .
docker run -p 3000:3000 football-analysis-gateway
```

## 📚 API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:3000/api/docs
- **Health Check**: http://localhost:3000/health

## 🔧 Configuration

Key environment variables in `.env`:

```env
# Application
NODE_ENV=development
PORT=3000
API_PREFIX=api/v1

# Python Backend
PYTHON_API_URL=http://localhost:8000
PYTHON_API_TIMEOUT=30000

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# JWT
JWT_SECRET=your-super-secret-jwt-key
JWT_EXPIRES_IN=24h

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://localhost:3002
```

## 📁 Project Structure

```
nestjs/
├── src/
│   ├── modules/
│   │   ├── analysis/          # Video analysis endpoints
│   │   ├── dna/               # Tactical DNA analysis
│   │   ├── simulation/        # Tactical simulations
│   │   ├── auth/              # Authentication & authorization
│   │   ├── websocket/         # Real-time communication
│   │   └── upload/            # File upload handling
│   ├── common/
│   │   ├── python-api/        # Python API communication
│   │   ├── redis/             # Redis service
│   │   └── logger/            # Logging service
│   ├── config/
│   │   └── configuration.ts   # App configuration
│   ├── app.module.ts          # Main application module
│   └── main.ts                # Application entry point
├── package.json
├── tsconfig.json
└── README.md
```

## 🔌 API Endpoints

### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/register` - User registration
- `GET /api/v1/auth/profile` - Get user profile
- `POST /api/v1/auth/validate-token` - Validate JWT token

### Analysis
- `POST /api/v1/analysis/upload` - Upload video for analysis
- `GET /api/v1/analysis/list` - List all analyses
- `GET /api/v1/analysis/:id/status` - Get analysis status
- `GET /api/v1/analysis/:id/results` - Get analysis results
- `GET /api/v1/analysis/:id/summary` - Get match summary
- `GET /api/v1/analysis/:id/insights` - Get tactical insights
- `GET /api/v1/analysis/:id/metrics` - Get performance metrics
- `GET /api/v1/analysis/:id/rich-data` - Get comprehensive data

### DNA Analysis
- `POST /api/v1/dna/team/:id/analyze` - Start DNA analysis
- `GET /api/v1/dna/team/:id/dna` - Get team DNA
- `GET /api/v1/dna/team/:id/summary` - Get DNA summary

### Simulation
- `POST /api/v1/simulation/start` - Start simulation
- `GET /api/v1/simulation/:id/status` - Get simulation status
- `GET /api/v1/simulation/:id/results` - Get simulation results

### Upload
- `POST /api/v1/upload/file` - Upload file

### WebSocket Events
- `analysis-started` - Analysis has started
- `analysis-progress` - Analysis progress update
- `analysis-completed` - Analysis completed
- `analysis-error` - Analysis error occurred
- `dna-analysis-started` - DNA analysis started
- `dna-analysis-completed` - DNA analysis completed
- `simulation-started` - Simulation started
- `simulation-progress` - Simulation progress update
- `simulation-completed` - Simulation completed

## 🔐 Authentication

The API uses JWT-based authentication. Include the token in the Authorization header:

```bash
Authorization: Bearer <your-jwt-token>
```

### Default User (for testing)
- Email: `admin@football-analysis.com`
- Password: `admin123`

## 🌐 WebSocket Connection

Connect to the WebSocket server:

```javascript
const socket = io('http://localhost:3000/analysis');

// Join an analysis room
socket.emit('join-analysis', { analysisId: 'your-analysis-id' });

// Listen for events
socket.on('analysis-progress', (data) => {
  console.log('Progress:', data.progress);
});

socket.on('analysis-completed', (data) => {
  console.log('Analysis completed:', data);
});
```

## 🧪 Testing

```bash
# Unit tests
yarn test

# E2E tests
yarn test:e2e

# Test coverage
yarn test:cov
```

## 📊 Monitoring

- **Health Check**: `GET /health`
- **Detailed Health**: `GET /api/v1/health`
- **Metrics**: Available through WebSocket connections

## 🚀 Deployment

### Production Checklist

1. Set `NODE_ENV=production`
2. Configure production Redis instance
3. Set secure JWT secret
4. Configure CORS origins
5. Set up SSL/TLS certificates
6. Configure reverse proxy (nginx)
7. Set up monitoring and logging

### Docker Deployment

```bash
# Build image
docker build -t football-analysis-gateway .

# Run with environment variables
docker run -d \
  --name football-gateway \
  -p 3000:3000 \
  -e NODE_ENV=production \
  -e PYTHON_API_URL=http://python-api:8000 \
  -e REDIS_HOST=redis-server \
  football-analysis-gateway
```

## 🔧 Development

### Adding New Modules

1. Create module directory in `src/modules/`
2. Implement service, controller, and DTOs
3. Add module to `app.module.ts`
4. Update Swagger tags and documentation

### Code Style

- Use TypeScript strict mode
- Follow NestJS conventions
- Add proper error handling
- Include Swagger documentation
- Write unit tests for services

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
- Check the API documentation at `/api/docs`
- Review the logs for error details
- Ensure Python API is running and accessible
- Verify Redis connection

---

**Happy coding!** 🚀⚽
