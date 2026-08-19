# Sokkary Backend Deployment Guide

## Deployment Platforms

This backend can be deployed to:
- Render (recommended)
- Railway
- Docker/Kubernetes
- Any platform supporting Python 3.11

## Quick Start (Render)

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Ready for deployment"
   git push
   ```

2. **Create Render Account**
   - Go to [render.com](https://render.com)
   - Sign up with GitHub

3. **Create New Web Service**
   - Click "New +"
   - Select "Web Service"
   - Connect your GitHub repository
   - Select `sokkary_backend` directory

4. **Configure Build**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Runtime: `Python 3.11`

5. **Set Environment Variables**
   - See `.env.example` for required variables
   - Set all required variables in Render dashboard

6. **Deploy**
   - Click "Deploy Web Service"
   - Wait for deployment to complete

## Quick Start (Railway)

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Ready for deployment"
   git push
   ```

2. **Create Railway Account**
   - Go to [railway.app](https://railway.app)
   - Sign up with GitHub

3. **Create New Project**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Select your repository

4. **Configure Service**
   - Root Directory: `sokkary_backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

5. **Set Environment Variables**
   - See `.env.example` for required variables
   - Set all required variables in Railway dashboard

6. **Deploy**
   - Click "Deploy"
   - Wait for deployment to complete

## Docker Deployment

1. **Build Docker Image**
   ```bash
   cd sokkary_backend
   docker build -t sokkary-backend .
   ```

2. **Run Container**
   ```bash
   docker run -p 8000:8000 \
     -e DATABASE_URL=postgresql://... \
     -e GROQ_API_KEY=... \
     -e GEMINI_API_KEY=... \
     -e SECRET_KEY=... \
     -e SOKKARY_CHROMA_PATH=/app/data/chroma \
     sokkary-backend
   ```

## Required Environment Variables

See `.env.example` for all required variables.

**Critical Variables:**
- `DATABASE_URL` - PostgreSQL connection string
- `SECRET_KEY` - JWT signing key (must be strong)
- `GROQ_API_KEY` - Groq API key
- `GEMINI_API_KEY` - Gemini API key
- `SOKKARY_CHROMA_PATH` - Path to ChromaDB storage

## ChromaDB Storage

ChromaDB requires persistent storage. Configure this based on your platform:

**Render:**
- Add a PostgreSQL disk (for database)
- Use Render Disk for ChromaDB: `/var/data/chroma`
- Set `SOKKARY_CHROMA_PATH=/var/data/chroma`

**Railway:**
- Use Railway Volume for ChromaDB
- Mount volume to `/data/chroma`
- Set `SOKKARY_CHROMA_PATH=/data/chroma`

**Docker:**
- Mount volume: `-v $(pwd)/data/chroma:/app/data/chroma`
- Set `SOKKARY_CHROMA_PATH=/app/data/chroma`

## Health Checks

The application provides two health endpoints:

- `GET /health` - Basic health check
- `GET /readiness` - Readiness check (verifies database and RAG provider)

Configure your platform to use `/health` for health checks.

## Troubleshooting

**Database Connection Issues:**
- Verify `DATABASE_URL` is correct
- Check PostgreSQL is accessible
- Ensure SSL is configured if required

**ChromaDB Issues:**
- Verify `SOKKARY_CHROMA_PATH` is correct
- Ensure directory exists and is writable
- Check disk space

**LLM Issues:**
- Verify API keys are correct
- Check API quotas
- Verify network connectivity

## Support

For deployment issues, check:
1. Render/Railway logs
2. Application logs at `/health`
3. Readiness check at `/readiness`
