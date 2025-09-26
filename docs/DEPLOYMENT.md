# 🚀 Football Tactical Analysis API - Deployment Guide

## Quick Deployment Options

### Option 1: Railway (Recommended - Easiest)

1. **Install Railway CLI:**
   ```bash
   yarn global add @railway/cli
   ```

2. **Login to Railway:**
   ```bash
   railway login
   ```

3. **Deploy:**
   ```bash
   railway init
   railway up
   ```

4. **Set Environment Variables:**
   ```bash
   railway variables set PORT=8000
   ```

### Option 2: Render

1. **Connect GitHub repository to Render**
2. **Create new Web Service**
3. **Use these settings:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
   - Python Version: 3.11

### Option 3: Heroku

1. **Install Heroku CLI**
2. **Create Heroku app:**
   ```bash
   heroku create your-app-name
   ```

3. **Deploy:**
   ```bash
   git add .
   git commit -m "Deploy API"
   git push heroku main
   ```

4. **Set environment:**
   ```bash
   heroku config:set PORT=8000
   ```

### Option 4: DigitalOcean App Platform

1. **Connect GitHub repository**
2. **Create new App**
3. **Configure:**
   - Source: GitHub repository
   - Build Command: `pip install -r requirements.txt`
   - Run Command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`

## Environment Variables

Set these in your deployment platform:

```bash
PORT=8000
PYTHONPATH=/app
```

## Frontend Connection

Once deployed, update your frontend to use the new API URL:

```javascript
// In your frontend code
const API_BASE_URL = 'https://your-backend-url.railway.app'; // or your chosen platform
```

## API Endpoints

Your deployed API will have these endpoints:

- `POST /analyze-video` - Upload and analyze video
- `GET /analysis/{id}/status` - Check analysis status
- `GET /analysis/{id}/results` - Get analysis results
- `GET /simulation/scenarios/create` - Create simulation scenarios
- `POST /simulation/simulate` - Run tactical simulations
- `GET /dna/team/{id}/analyze-dna` - Analyze team DNA
- And 60+ more endpoints!

## Health Check

Test your deployment:
```bash
curl https://your-backend-url.railway.app/health
```

## Troubleshooting

1. **Import errors:** Make sure all dependencies are in requirements.txt
2. **Port issues:** Ensure PORT environment variable is set
3. **File uploads:** Check that uploads directory is writable
4. **Memory issues:** Consider upgrading to a higher tier plan for ML models

## Cost Estimates

- **Railway:** $5/month starter plan
- **Render:** Free tier available, $7/month for production
- **Heroku:** $7/month basic plan
- **DigitalOcean:** $12/month basic plan
