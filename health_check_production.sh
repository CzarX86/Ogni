#!/bin/bash
# Script de alertas via WhatsApp usando Evolution API com Health Checks

# Configurações
EVOLUTION_URL="http://localhost:8080"
API_KEY="psico_admin_key_2026_x7y9"
INSTANCE_NAME="psicosecretary_auth"
ADMIN_NUMBER="5511998102185"  # Número do admin (sem + ou espaços)

LOG_FILE="/home/julio/health_check_$(date +%Y%m%d).log"

echo "=== VERIFICAÇÃO DE SAÚDE - $(date) ===" > $LOG_FILE

# Verificações básicas
CONTAINERS_OK=$(docker ps --format "table {{.Names}}" 2>/dev/null | grep -E "(evolution|postgres|redis)" 2>/dev/null | wc -l || echo "0")
API_STATUS=$(curl -s --max-time 10 http://localhost:8080/ 2>/dev/null | grep -q "working" && echo "OK" || echo "FAIL")
DISK_USAGE=$(df / 2>/dev/null | tail -1 2>/dev/null | awk '{print $5}' 2>/dev/null | sed 's/%//' 2>/dev/null || echo "0")

# Verificações de memória e CPU
MEM_TOTAL=$(free -m | awk 'NR==2{printf "%.0f", $2}')
MEM_USED=$(free -m | awk 'NR==2{printf "%.0f", $3}')
MEM_FREE=$(free -m | awk 'NR==2{printf "%.0f", $4}')

# Evitar divisão por zero
if [ $MEM_TOTAL -gt 0 ] 2>/dev/null; then
    MEM_PERCENT=$((MEM_USED * 100 / MEM_TOTAL))
else
    MEM_PERCENT=0
fi

# CPU usage com fallback para evitar erros
CPU_USAGE=$(top -bn1 2>/dev/null | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" 2>/dev/null | awk '{print 100 - $1}' 2>/dev/null || echo "0")

echo "Containers: $CONTAINERS_OK/3" >> $LOG_FILE
echo "API: $API_STATUS" >> $LOG_FILE
echo "Disco: ${DISK_USAGE}%" >> $LOG_FILE
echo "Memória: ${MEM_PERCENT}%" >> $LOG_FILE
echo "CPU: ${CPU_USAGE}%" >> $LOG_FILE

# Verificações de Health Check
check_health() {
    local service=$1
    if docker ps --filter "name=$service" --format "{{.Status}}" 2>/dev/null | grep -q "healthy" 2>/dev/null; then
        echo "HEALTHY"
    elif docker ps --filter "name=$service" --format "{{.Status}}" 2>/dev/null | grep -q "unhealthy" 2>/dev/null; then
        echo "UNHEALTHY"
    else
        echo "UNKNOWN"
    fi
}

POSTGRES_HEALTH=$(check_health evolution_postgres)
REDIS_HEALTH=$(check_health evolution_redis)
EVOLUTION_HEALTH=$(check_health evolution_api)

echo "PostgreSQL Health: $POSTGRES_HEALTH" >> $LOG_FILE
echo "Redis Health: $REDIS_HEALTH" >> $LOG_FILE
echo "Evolution API Health: $EVOLUTION_HEALTH" >> $LOG_FILE

# Função para enviar WhatsApp
send_whatsapp() {
    local message="$1"

    curl -s -X POST "${EVOLUTION_URL}/message/sendText/${INSTANCE_NAME}" \
         -H "apikey: ${API_KEY}" \
         -H "Content-Type: application/json" \
         -d "{
           \"number\": \"${ADMIN_NUMBER}\",
           \"text\": \"🚨 PSICOSECRETARY ALERT 🚨\\n\\n${message}\",
           \"delay\": 0
         }" >/dev/null
}

# Verificar alertas críticos
ALERTS=0
ALERT_MESSAGE=""

if [ $CONTAINERS_OK -lt 3 ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Containers faltando! Apenas $CONTAINERS_OK/3 ativos\\n"
    ((ALERTS++))
fi

if [ "$API_STATUS" = "FAIL" ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Evolution API offline!\\n"
    ((ALERTS++))
fi

if [ "$POSTGRES_HEALTH" = "UNHEALTHY" ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}PostgreSQL com problemas!\\n"
    ((ALERTS++))
fi

if [ "$REDIS_HEALTH" = "UNHEALTHY" ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Redis com problemas!\\n"
    ((ALERTS++))
fi

if [ "$EVOLUTION_HEALTH" = "UNHEALTHY" ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Evolution API com problemas!\\n"
    ((ALERTS++))
fi

if [ $DISK_USAGE -gt 90 ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Disco quase cheio! Uso: ${DISK_USAGE}%\\n"
    ((ALERTS++))
fi

if [ $MEM_PERCENT -gt 90 ]; then
    ALERT_MESSAGE="${ALERT_MESSAGE}Memória alta! Uso: ${MEM_PERCENT}%\\n"
    ((ALERTS++))
fi

# Verificar CPU (usando awk em vez de bc para evitar dependências)
CPU_INT=$(echo $CPU_USAGE | awk '{print int($1)}')
if [ $CPU_INT -gt 90 ] 2>/dev/null; then
    ALERT_MESSAGE="${ALERT_MESSAGE}CPU alta! Uso: ${CPU_USAGE}%\\n"
    ((ALERTS++))
fi

# Enviar alertas críticos (sempre, a qualquer hora)
if [ $ALERTS -gt 0 ]; then
    send_whatsapp "${ALERT_MESSAGE}⏰ $(date)"
fi

# Status diário OK — envia apenas 1x/dia (entre 5:30 e 6:29 da manhã)
# Alertas de ERRO são enviados a qualquer momento pelo bloco acima
CURRENT_HOUR=$(date +%H)
if [ $ALERTS -eq 0 ] && [ "$CURRENT_HOUR" = "06" ]; then
    send_whatsapp "✅ Sistema OK\\nContainers: $CONTAINERS_OK/3\\nPostgreSQL: $POSTGRES_HEALTH ✅\\nRedis: $REDIS_HEALTH ✅\\nEvolution API: $EVOLUTION_HEALTH ✅\\nDisco: ${DISK_USAGE}%\\nMemória: ${MEM_PERCENT}%\\nCPU: ${CPU_USAGE}%\\n⏰ $(date)"
fi

echo "✅ Relatório salvo e alertas enviados via WhatsApp"