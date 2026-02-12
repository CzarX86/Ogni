#!/bin/bash
# Script de Verificação Pós-Deploy - PsicoSecretary

echo "🔍 VERIFICAÇÃO PÓS-DEPLOY - $(date)"
echo "==================================="

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_service() {
    local service=$1
    local expected=$2

    if docker ps --filter "name=$service" --format "{{.Names}}" | grep -q "$service"; then
        echo -e "${GREEN}✅ $service: RODANDO${NC}"

        # Verificar health check se disponível
        if docker ps --filter "name=$service" --format "{{.Status}}" | grep -q "healthy"; then
            echo -e "${GREEN}   Health: HEALTHY${NC}"
        elif docker ps --filter "name=$service" --format "{{.Status}}" | grep -q "unhealthy"; then
            echo -e "${RED}   Health: UNHEALTHY${NC}"
        else
            echo -e "${YELLOW}   Health: UNKNOWN${NC}"
        fi
    else
        echo -e "${RED}❌ $service: PARADO${NC}"
    fi
}

echo ""
echo "🐳 STATUS DOS CONTAINERS:"
check_service "evolution_api" "evolution_api"
check_service "evolution_postgres" "evolution_postgres"
check_service "evolution_redis" "evolution_redis"

echo ""
echo "🌐 VERIFICAÇÃO DE CONECTIVIDADE:"

# Testar API
if curl -s --max-time 5 http://localhost:8080/ | grep -q "working"; then
    echo -e "${GREEN}✅ Evolution API: ACESSÍVEL${NC}"
else
    echo -e "${RED}❌ Evolution API: INACESSÍVEL${NC}"
fi

# Testar health check script
echo ""
echo "📊 VERIFICAÇÃO DO HEALTH CHECK:"
if [ -f "/home/julio/health_check.sh" ]; then
    echo -e "${GREEN}✅ Script health_check.sh existe${NC}"

    if [ -x "/home/julio/health_check.sh" ]; then
        echo -e "${GREEN}✅ Script é executável${NC}"
    else
        echo -e "${RED}❌ Script não é executável${NC}"
    fi
else
    echo -e "${RED}❌ Script health_check.sh não encontrado${NC}"
fi

# Verificar cron job
echo ""
echo "⏰ VERIFICAÇÃO DO CRON:"
if crontab -l | grep -q "health_check.sh"; then
    echo -e "${GREEN}✅ Cron job configurado${NC}"
    crontab -l | grep "health_check.sh"
else
    echo -e "${RED}❌ Cron job não encontrado${NC}"
fi

# Verificar uso de recursos
echo ""
echo "💾 USO DE RECURSOS:"
echo "Memória: $(free -h | awk 'NR==2{printf "%.0f%% used", $3*100/$2}')"
echo "CPU: $(top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1"%"}')"
echo "Disco: $(df / | tail -1 | awk '{print $5}') usado"

# Verificar backups
echo ""
echo "💾 BACKUPS RECENTES:"
ls -la /home/julio/backup_* 2>/dev/null | head -5 || echo "Nenhum backup encontrado"

echo ""
echo "🎯 VERIFICAÇÃO CONCLUÍDA!"
echo "Se tudo estiver verde, o deploy foi bem-sucedido!"