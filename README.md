# Football Tactical Analysis Platform

A comprehensive monorepo for football/soccer tactical analysis using computer vision and machine learning.

## 🏗️ Architecture

This is a **monorepo** containing two main applications:

```
turbo-umbrella/
├── apps/
│   ├── api-gateway/          # NestJS API Gateway (TypeScript)
│   │   ├── src/
│   │   ├── prisma/
│   │   └── package.json
│   └── ml-core/              # ML/CV Processing Core (Python)
│       ├── backend/
│       │   ├── api/          # FastAPI endpoints
│       │   ├── core/         # Analysis logic
│       │   └── database/
│       ├── requirements.txt
│       └── pyrightconfig.json
├── models/                   # ML model weights
│   └── yolov8n.pt
├── scripts/                  # Utility scripts
│   ├── init_database.py
│   └── setup_env.py
├── infrastructure/           # Docker & deployment
│   ├── docker-compose.yml
│   └── Dockerfile
└── docs/                     # Documentation

```

### Components

1. **API Gateway** (`apps/api-gateway`)
   - **Tech**: NestJS 10, TypeScript 5.1, Prisma, Socket.io
   - **Purpose**: Main entry point, authentication, real-time communication
   - **Port**: 3000

2. **ML Core** (`apps/ml-core`)
   - **Tech**: FastAPI, Python 3.10+, OpenCV, Ultralytics (YOLOv8)
   - **Purpose**: Video processing, tactical analysis, ML inference
   - **Port**: 8000

## 🚀 Quick Start

### Prerequisites
- Node.js >= 18.0.0
- Python >= 3.10
- PostgreSQL >= 14
- Docker (optional)

### Setup

1. **Clone and setup environment**
   ```bash
   git clone <repo-url>
   cd turbo-umbrella
   python scripts/setup_env.py
   ```

2. **Configure environment variables**
   - Edit `.env` (root)
   - Edit `apps/api-gateway/.env`
   - Edit `apps/ml-core/.env`

3. **Initialize database**
   ```bash
   python scripts/init_database.py
   ```

4. **Install dependencies**
   ```bash
   # API Gateway
   cd apps/api-gateway
   npm install
   
   # ML Core
   cd ../ml-core
   pip install -r requirements.txt
   ```

5. **Run applications**
   ```bash
   # Terminal 1: API Gateway
   cd apps/api-gateway
   npm run start:dev
   
   # Terminal 2: ML Core
   cd apps/ml-core
   uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Using Docker

```bash
cd infrastructure
docker-compose up
```

## 📁 Project Structure

### API Gateway (`apps/api-gateway`)
- `src/modules/` - Feature modules (auth, analysis, players, teams, etc.)
- `src/common/` - Shared utilities, guards, decorators
- `prisma/` - Database schema and migrations

### ML Core (`apps/ml-core/backend`)
- `api/` - FastAPI routes and request handlers
  - `services/` - Business logic services
  - `validators.py` - Input validation
  - `exceptions.py` - Custom exceptions
- `core/` - Analysis engine
  - `detection/` - Object detection (YOLO)
  - `tracking/` - Player tracking
  - `analysis/` - Tactical analysis algorithms
    - `metrics/` - Positioning & insights calculators
    - `field/` - Field detection strategies
- `database/` - Database models and connections
- `tests/` - Unit and integration tests

## 🧪 Testing

```bash
# ML Core tests
cd apps/ml-core
python -m pytest

# API Gateway tests
cd apps/api-gateway
npm test
```

## 📊 Key Features

- **Real-time Video Analysis**: Upload match videos for tactical analysis
- **Player Detection & Tracking**: YOLOv8-based detection with multi-object tracking
- **Formation Recognition**: Automatic formation detection (4-4-2, 4-3-3, etc.)
- **Tactical Insights**: Compactness, pressure zones, space control analysis
- **DNA Analysis**: Team playing style profiling
- **WebSocket Support**: Real-time updates during processing

## 🔒 Security

- File upload validation with magic byte checking
- Filename sanitization to prevent path traversal
- JWT authentication (API Gateway)
- Rate limiting and CORS configuration

## 🛠️ Development

### Code Quality
- **Python**: pytest, pyright type checking
- **TypeScript**: ESLint, Prettier, Jest

### Architecture Principles
- Clean separation between API and ML layers
- Dependency injection
- Strategy pattern for detection algorithms
- Service-oriented architecture

## 📝 License

MIT

## 👥 Contributors

Daniell Gjoka

---

For detailed documentation, see the `docs/` directory.
