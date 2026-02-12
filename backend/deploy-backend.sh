#!/bin/bash

# PsicoSecretary Backend Deployment Script
# This script prepares the environment and starts the backend container.

set -e

echo "🚀 Starting PsicoSecretary Backend Deployment..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found in $(pwd)"
    exit 1
fi

# Check for required environment variables
REQUIRED_VARS=("OPENAI_API_KEY" "FIREBASE_SERVICE_ACCOUNT_PATH" "EVOLUTION_API_URL" "EVOLUTION_API_KEY" "AUTH_WHATSAPP_INSTANCE_NAME")
for var in "${REQUIRED_VARS[@]}"; do
    if ! grep -q "^$var=" .env; then
        echo "⚠️  Warning: $var is not set in .env"
    fi
done

# Optional but recommended variables
OPTIONAL_VARS=("PUBLIC_APP_URL" "SUPERVISION_REMINDER_WORKER_ENABLED" "SUPERVISION_REMINDER_INTERVAL_MINUTES")
for var in "${OPTIONAL_VARS[@]}"; do
    if ! grep -q "^$var=" .env; then
        echo "ℹ️  Info: $var is not set in .env (using backend default)."
    fi
done

# Check if service account key exists
SERVICE_ACCOUNT=$(grep "^FIREBASE_SERVICE_ACCOUNT_PATH=" .env | cut -d '=' -f2)
if [ ! -f "$SERVICE_ACCOUNT" ]; then
    echo "⚠️  Warning: Firebase Service Account file '$SERVICE_ACCOUNT' not found."
fi

echo "📦 Building and starting containers..."
docker-compose down
docker-compose up -d --build

echo "✅ Deployment successful!"
echo "📡 Backend is running at http://localhost:${PORT:-8080}"
echo "📝 Use 'docker-compose logs -f' to view traffic."
