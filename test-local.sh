#!/bin/bash
# Script robusto de teste da Evolution API com health checks

set -e

# Cores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +%H:%M:%S)] $1${NC}"
}

info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[WARN] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
}

# Verificar se Docker está rodando
if ! docker info >/dev/null 2>&1; then
    error "Docker não está rodando. Inicie o OrbStack primeiro."
    exit 1
fi

log "🐳 Iniciando teste robusto da Evolution API com Health Checks"

# Parar containers existentes
info "Parando containers existentes..."
docker compose -f docker-compose.local.yml down -v 2>/dev/null || true

# Limpar volumes antigos
info "Limpando volumes antigos..."
docker volume rm evolution_postgres_data evolution_redis_data evolution_instances 2>/dev/null || true

# Subir os serviços
log "🚀 Subindo Evolution API com health checks..."
docker compose -f docker-compose.local.yml up -d

# Aguardar inicialização com health checks
log "🏥 Aguardando health checks dos serviços..."

# Função para verificar health check
wait_for_healthy() {
    local service=$1
    local max_attempts=30
    local attempt=1

    info "Aguardando $service ficar saudável..."

    while [ $attempt -le $max_attempts ]; do
        if docker compose -f docker-compose.local.yml ps $service | grep -q "healthy"; then
            log "✅ $service está saudável!"
            return 0
        fi

        if docker compose -f docker-compose.local.yml ps $service | grep -q "unhealthy\|exited"; then
            error "❌ $service falhou no health check"
            docker compose -f docker-compose.local.yml logs $service
            return 1
        fi

        echo -n "."
        sleep 10
        ((attempt++))
    done

    error "⏰ Timeout aguardando $service ficar saudável"
    return 1
}

# Aguardar PostgreSQL
wait_for_healthy postgres

# Aguardar Redis
wait_for_healthy redis

# Aguardar Evolution API
wait_for_healthy evolution-api

log "🎉 Todos os serviços estão saudáveis!"

# Verificar status final
info "Verificando status final dos containers..."
docker compose -f docker-compose.local.yml ps

# Testar endpoints da Evolution API
log "🧪 Testando endpoints da Evolution API..."

API_URL="http://localhost:8080"
API_KEY="test_key_2026"

# Função para testar endpoint
test_endpoint() {
    local endpoint=$1
    local description=$2

    echo -n "Testing $description... "
    if curl -s --max-time 10 -H "apikey: $API_KEY" "$API_URL$endpoint" >/dev/null 2>&1; then
        echo "✅ OK"
    else
        echo "❌ FAIL"
    fi
}

echo ""
echo "=== TESTE DE ENDPOINTS ==="

# Endpoint raiz
test_endpoint "/" "API Root"

# Status da instância
test_endpoint "/instance/status" "Instance Status"

# Conectar instância (se existir)
test_endpoint "/instance/connect" "Instance Connect"

# Buscar instâncias
test_endpoint "/instance/fetch" "Fetch Instances"

# Verificar conectividade com WhatsApp (se instância existir)
test_endpoint "/instance/connectionState" "Connection State"

echo ""
log "📋 Verificando logs dos serviços..."

# Logs do PostgreSQL
echo "=== POSTGRESQL LOGS ==="
docker compose -f docker-compose.local.yml logs postgres | tail -5

echo ""
echo "=== REDIS LOGS ==="
docker compose -f docker-compose.local.yml logs redis | tail -5

echo ""
echo "=== EVOLUTION API LOGS ==="
docker compose -f docker-compose.local.yml logs evolution-api | tail -10

echo ""
log "🎯 Teste concluído!"
info "Para parar: docker compose -f docker-compose.local.yml down"
info "Para logs completos: docker compose -f docker-compose.local.yml logs -f"