# 🏗️ Football Tactical Analysis System - Hybrid Architecture

## Overview
This is a **hybrid Python/NestJS system** that provides comprehensive AI-powered tactical analysis for football matches using computer vision and machine learning. The system combines the power of Python for ML/AI processing with NestJS for modern web API management.

## 🎯 Architecture
```
Frontend → NestJS Gateway (3000) → Python ML API (8000) → Redis (6379)
```

- **Python Backend**: FastAPI-based ML/AI processing with OpenCV, YOLO, scikit-learn
- **NestJS Gateway**: Modern API gateway with real-time WebSocket features
- **Redis**: Caching, message queues, and session storage
- **Shared Storage**: File uploads and analysis results

## 🚀 Features

### Core Analysis
- **Real-time Video Processing**: Live player and ball detection
- **Formation Recognition**: Automatic tactical formation detection
- **Tactical Events**: Goal attempts, passes, defensive actions
- **Performance Metrics**: Advanced analytics and insights

### Advanced Features
- **Tactical DNA**: Team analysis and evolution tracking
- **Simulation Engine**: What-if scenario analysis
- **Real-time Updates**: WebSocket-based live progress
- **Authentication**: JWT-based user management
- **Modern API**: Swagger docs, validation, rate limiting

## 🛠️ Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- Redis server

### One-Command Setup
```bash
# Clone and start the hybrid system
git clone <repository-url>
cd turbo-umbrella
./start-hybrid.sh
```

### Manual Setup
```bash
# 1. Start Redis
redis-server

# 2. Start Python API
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000

# 3. Start NestJS Gateway
cd nestjs
yarn install
yarn start:dev
```

## 🌐 Access URLs

- **NestJS API Gateway**: http://localhost:3000
- **API Documentation**: http://localhost:3000/api/docs
- **Python ML API**: http://localhost:8000
- **Python API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:3000/health

## 🔐 Default Credentials
- **Email**: admin@football-analysis.com
- **Password**: admin123

## 📡 API Examples

### Upload Video for Analysis
```bash
curl -X POST "http://localhost:3000/api/v1/analysis/upload" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "video=@match.mp4"
```

### Get Analysis Results
```bash
curl "http://localhost:3000/api/v1/analysis/ANALYSIS_ID/results" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### WebSocket Connection
```javascript
const socket = io('http://localhost:3000/analysis');
socket.emit('join-analysis', { analysisId: 'your-analysis-id' });
socket.on('analysis-progress', (data) => {
  console.log(`Progress: ${data.progress}%`);
});
```

## 📁 Project Structure

```
turbo-umbrella/
├── api/                    # Python FastAPI Backend
├── src/                    # Python ML/AI Modules
├── nestjs/                 # NestJS API Gateway
├── uploads/                # Shared File Storage
├── results/                # Analysis Results
├── start-hybrid.sh         # Startup Script
└── HYBRID_ARCHITECTURE.md  # Detailed Architecture Guide
```

## 🔧 Development

### Adding New Features

1. **Python Backend**: Add ML/AI logic in `src/` and API endpoints in `api/`
2. **NestJS Gateway**: Create modules in `nestjs/src/modules/`
3. **Frontend**: Use NestJS endpoints for all API communication

### Testing
```bash
# Test Python API
curl http://localhost:8000/health

# Test NestJS Gateway
curl http://localhost:3000/health

# Test WebSocket
# Use WebSocket client to connect to ws://localhost:3000/analysis
```

## 🚀 Deployment

### Docker Compose
```bash
cd nestjs
docker-compose up -d
```

### Production
- Set up reverse proxy (nginx)
- Configure SSL certificates
- Use process managers (PM2, systemd)
- Set up monitoring and logging

## 📊 System Benefits

### ✅ Why Hybrid Architecture?
- **Best Performance**: Python for ML, Node.js for web APIs
- **Real-time Features**: WebSocket support for live updates
- **Modern Development**: TypeScript, validation, documentation
- **Scalability**: Independent service scaling
- **Developer Experience**: Familiar tools for each layer

### 🎯 Use Cases
- **Football Clubs**: Tactical analysis and player development
- **Coaches**: Match preparation and strategy planning
- **Analysts**: Data-driven insights and reporting
- **Media**: Match analysis and commentary
- **Academies**: Training and development programs

## 🔮 Roadmap

- [ ] **Phase 1**: ✅ Hybrid architecture implementation
- [ ] **Phase 2**: Database integration (PostgreSQL)
- [ ] **Phase 3**: Advanced caching and message queues
- [ ] **Phase 4**: Microservices orchestration
- [ ] **Phase 5**: AI model improvements and new features

## 📚 Documentation

- **[Hybrid Architecture Guide](HYBRID_ARCHITECTURE.md)**: Detailed technical documentation
- **[NestJS Gateway Docs](nestjs/README.md)**: API gateway documentation
- **[Tactical DNA Guide](docs/TACTICAL_DNA_FRONTEND_README.md)**: Frontend implementation guide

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
