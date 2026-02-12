#!/bin/bash
# Script avançado de monitoramento de health checks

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

# Função para verificar health check com retry
check_service_health() {
    local service=$1
    local max_attempts=10
    local attempt=1

    info "Verificando health check de $service..."

    while [ $attempt -le $max_attempts ]; do
        if docker compose -f docker-compose.local.yml ps $service | grep -q "healthy"; then
            log "✅ $service: HEALTHY"
            return 0
        elif docker compose -f docker-compose.local.yml ps $service | grep -q "unhealthy"; then
            warn "$service está unhealthy, tentando novamente..."
        elif docker compose -f docker-compose.local.yml ps $service | grep -q "starting\|created"; then
            info "$service ainda inicializando..."
        else
            error "$service não encontrado ou parado"
            return 1
        fi

        echo -n "Tentativa $attempt/$max_attempts... "
        sleep 15
        ((attempt++))
    done

    error "⏰ Timeout: $service não ficou healthy após $max_attempts tentativas"
    return 1
}

# Função para testar conectividade manual
test_postgres_connection() {
    info "Testando conectividade PostgreSQL..."
    if docker compose -f docker-compose.local.yml exec -T postgres psql -U evolution -d evolution -c "SELECT version();" >/dev/null 2>&1; then
        log "✅ PostgreSQL: Conexão OK"
        return 0
    else
        error "❌ PostgreSQL: Falha na conexão"
        return 1
    fi
}

test_redis_connection() {
    info "Testando conectividade Redis..."
    if docker compose -f docker-compose.local.yml exec -T redis redis-cli ping | grep -q "PONG"; then
        log "✅ Redis: Conexão OK"
        return 0
    else
        error "❌ Redis: Falha na conexão"
        return 1
    fi
}

test_api_endpoints() {
    local api_url="http://localhost:8080"
    local api_key="test_key_2026"

    info "Testando endpoints da Evolution API..."

    # Teste básico
    if curl -s --max-time 5 "$api_url/" >/dev/null 2>&1; then
        log "✅ API: Endpoint raiz OK"
    else
        error "❌ API: Endpoint raiz falhou"
        return 1
    fi

    # Teste com autenticação
    if curl -s --max-time 5 -H "apikey: $api_key" "$api_url/instance/status" >/dev/null 2>&1; then
        log "✅ API: Status com auth OK"
    else
        warn "⚠️ API: Status com auth falhou (pode ser normal se não há instâncias)"
    fi

    return 0
}

# Verificar se Docker está rodando
if ! docker info >/dev/null 2>&1; then
    error "Docker não está rodando. Inicie o OrbStack primeiro."
    exit 1
fi

log "🏥 Iniciando monitoramento robusto de health checks"

# Verificar status dos containers
info "Status atual dos containers:"
docker compose -f docker-compose.local.yml ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

echo ""

# Testar health checks
check_service_health postgres
postgres_ok=$?

check_service_health redis
redis_ok=$?

check_service_health evolution-api
api_ok=$?

echo ""

# Testes manuais de conectividade
if [ $postgres_ok -eq 0 ]; then
    test_postgres_connection
fi

if [ $redis_ok -eq 0 ]; then
    test_redis_connection
fi

if [ $api_ok -eq 0 ]; then
    test_api_endpoints
fi

echo ""

# Relatório final
log "📊 RELATÓRIO FINAL:"
echo "PostgreSQL Health Check: $([ $postgres_ok -eq 0 ] && echo "✅ PASS" || echo "❌ FAIL")"
echo "Redis Health Check: $([ $redis_ok -eq 0 ] && echo "✅ PASS" || echo "❌ FAIL")"
echo "Evolution API Health Check: $([ $api_ok -eq 0 ] && echo "✅ PASS" || echo "❌ FAIL")"

if [ $postgres_ok -eq 0 ] && [ $redis_ok -eq 0 ] && [ $api_ok -eq 0 ]; then
    log "🎉 Todos os health checks passaram!"
    exit 0
else
    error "❌ Alguns health checks falharam"
    echo ""
    info "Logs detalhados:"
    echo "=== POSTGRESQL ==="
    docker compose -f docker-compose.local.yml logs postgres | tail -5
    echo ""
    echo "=== REDIS ==="
    docker compose -f docker-compose.local.yml logs redis | tail -5
    echo ""
    echo "=== EVOLUTION API ==="
    docker compose -f docker-compose.local.yml logs evolution-api | tail -10
    exit 1
fi