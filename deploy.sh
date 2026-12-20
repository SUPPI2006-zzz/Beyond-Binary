#!/bin/bash
# Production Deployment Script for Beyond Binary

set -e

echo "================================"
echo "Beyond Binary - Production Deploy"
echo "================================"

# Check environment
if [ -z "$DATABASE_URL" ]; then
  echo "ERROR: DATABASE_URL not set"
  exit 1
fi

if [ -z "$NEON_AUTH_BASE_URL" ]; then
  echo "ERROR: NEON_AUTH_BASE_URL not set"
  exit 1
fi

# Set production environment
export BEYOND_BINARY_ENV=production

echo ""
echo "1. Installing backend dependencies..."
pip install -r backend/requirements.txt

echo ""
echo "2. Setting up database schema..."
python backend/scripts/setup_neon.py

echo ""
echo "3. Seeding base data..."
python -m backend.scripts.seed

echo ""
echo "4. Creating demo credentials (optional)..."
python backend/scripts/seed_complete_demo.py || echo "Credentials already exist, skipping..."

echo ""
echo "5. Building frontend..."
cd frontend
npm install
npm run build
cd ..

echo ""
echo "================================"
echo "✅ Deployment Complete!"
echo "================================"
echo ""
echo "Backend ready to serve on port 5000"
echo "Frontend built in frontend/dist/"
echo ""
echo "Start backend with:"
echo "  python -m flask --app backend.app:create_app() run --host=0.0.0.0 --port=5000"
