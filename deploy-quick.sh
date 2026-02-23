#!/bin/bash
# PsicoSecretary - Deploy Rápido Firebase + Google Cloud
# Frontend: Firebase Hosting
# Backend: Google Cloud Run

set -e

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"; }
error() { echo -e "${RED}[$(date +'%H:%M:%S')] ERRO: $1${NC}"; }
info() { echo -e "${BLUE}[$(date +'%H:%M:%S')] INFO: $1${NC}"; }

echo "🚀 PSICOSECRETARY - DEPLOY"
echo "=========================="
echo ""

# 1. Verificar autenticação Firebase
log "Verificando Firebase..."
if ! firebase projects:list 2>&1 | grep -q "gestio-digital"; then
    error "Firebase não autenticado ou projeto não configurado"
    echo "Execute: firebase login"
    echo "Depois: firebase use gestio-digital"
    exit 1
fi

# 2. Verificar autenticação Google Cloud
log "Verificando Google Cloud..."
PROJECT=$(gcloud config get-value project 2>/dev/null)
if [ "$PROJECT" != "gestio-digital" ]; then
    info "Configurando projeto gestio-digital..."
    gcloud config set project gestio-digital
fi

# 3. Build e Deploy Backend
log "📦 Build backend Docker..."
cd backend

if [ ! -f .env ]; then
    error ".env não encontrado no backend"
    exit 1
fi

docker build -t gcr.io/gestio-digital/psicosecretary-backend:latest .

log "📤 Push para Google Container Registry..."
gcloud auth configure-docker --quiet
docker push gcr.io/gestio-digital/psicosecretary-backend:latest

log "🚀 Deploy Cloud Run..."
gcloud run deploy psicosecretary-backend \
    --image gcr.io/gestio-digital/psicosecretary-backend:latest \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --port 8080 \
    --memory 1Gi \
    --cpu 1 \
    --max-instances 10 \
    --timeout 300 \
    --concurrency 80 \
    --set-env-vars="NODE_ENV=production"

BACKEND_URL=$(gcloud run services describe psicosecretary-backend --region us-central1 --format="value(status.url)")
log "✅ Backend: $BACKEND_URL"

cd ..

# 4. Atualizar config frontend
log "📝 Atualizando configuração frontend..."
cat > frontend/.env.production << EOF
VITE_API_URL=$BACKEND_URL
VITE_FIREBASE_API_KEY=AIzaSyDYbwMDJYowE1IovSY5SHfCGpOhKcGezF0
VITE_FIREBASE_AUTH_DOMAIN=gestio-digital.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=gestio-digital
VITE_FIREBASE_STORAGE_BUCKET=gestio-digital.firebasestorage.app
VITE_FIREBASE_MESSAGING_SENDER_ID=1051986726305
VITE_FIREBASE_APP_ID=1:1051986726305:web:3563b8047bff36d3db4fe0
EOF

# 5. Deploy Frontend
log "🎨 Build frontend..."
cd frontend
pnpm install
pnpm build

log "📤 Deploy Firebase Hosting..."
firebase deploy --only hosting

cd ..

# 6. Resumo
echo ""
echo "=================================="
log "🎉 DEPLOY COMPLETO!"
echo "=================================="
echo ""
info "🌐 Frontend: https://psicosecretary.web.app"
info "🚀 Backend: $BACKEND_URL"
echo ""
info "📊 Monitorar:"
echo "   gcloud run services describe psicosecretary-backend --region us-central1"
echo "   gcloud logs read 'resource.type=cloud_run_revision' --limit 50"
echo ""
info "🔄 Rollback (se necessário):"
echo "   gcloud run revisions delete REVISION_NAME --region us-central1"
echo ""
