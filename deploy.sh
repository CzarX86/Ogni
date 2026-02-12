#!/bin/bash
# Script de Deploy Completo - PsicoSecretary VPS
# Data: $(date)

set -e  # Para o script em caso de erro

echo "🚀 INICIANDO DEPLOY - $(date)"
echo "================================="

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Função de log
log() {
    echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%H:%M:%S')] ERRO: $1${NC}"
}

warning() {
    echo -e "${YELLOW}[$(date +'%H:%M:%S')] AVISO: $1${NC}"
}

# ========================================
# VALIDAÇÃO DE IMAGEM DOCKER (anti-regressão)
# ========================================
COMPOSE_FILE="/home/julio/docker-compose.yml"
EVOLUTION_COMPOSE="${COMPOSE_FILE}"

# Verificar se o docker-compose NÃO referencia o repo abandonado
if [ -f "$EVOLUTION_COMPOSE" ]; then
    if grep -q "atendai/evolution-api" "$EVOLUTION_COMPOSE"; then
        error "⛔ DEPLOY BLOQUEADO!"
        error "O docker-compose.yml referencia 'atendai/evolution-api' (repo abandonado)."
        error "Use 'evoapicloud/evolution-api:vX.Y.Z' com versão pinada."
        error "Veja .evolution-version para a versão correta."
        exit 1
    fi

    if grep -q "evolution-api:latest" "$EVOLUTION_COMPOSE"; then
        error "⛔ DEPLOY BLOQUEADO!"
        error "O docker-compose.yml usa tag ':latest'. Use uma versão pinada (ex: v2.3.7)."
        exit 1
    fi

    log "✅ Validação de imagem Docker passou"
fi

# Criar diretório de backup
BACKUP_DIR="/home/julio/backup_$(date +%Y%m%d_%H%M%S)"
log "Criando backup em: $BACKUP_DIR"
mkdir -p $BACKUP_DIR

# Backup dos arquivos atuais
log "Fazendo backup dos arquivos atuais..."
if [ -f "/home/julio/docker-compose.yml" ]; then
    cp /home/julio/docker-compose.yml $BACKUP_DIR/
fi
if [ -f "/home/julio/health_check.sh" ]; then
    cp /home/julio/health_check.sh $BACKUP_DIR/
fi
if [ -f "/home/julio/docker-compose.evolution.yml" ]; then
    cp /home/julio/docker-compose.evolution.yml $BACKUP_DIR/
fi

# Backup das configurações do cron
if [ -f "/var/spool/cron/crontabs/julio" ]; then
    cp /var/spool/cron/crontabs/julio $BACKUP_DIR/cron_backup
fi

log "Backup concluído!"

# Copiar novos arquivos
log "Copiando novos arquivos..."
if [ -f "/home/julio/docker-compose.evolution.yml" ]; then
    cp /home/julio/docker-compose.evolution.yml /home/julio/docker-compose.yml
    log "✅ docker-compose.yml atualizado"
else
    warning "docker-compose.evolution.yml não encontrado em /home/julio/"
fi

if [ -f "/home/julio/health_check.sh" ]; then
    log "✅ health_check.sh já está em /home/julio/"
else
    warning "health_check.sh não encontrado em /home/julio/"
fi

# Tornar executável
chmod +x /home/julio/health_check.sh

# Parar containers atuais
log "Parando containers atuais..."
docker compose -f /home/julio/docker-compose.yml down || warning "Erro ao parar containers"

# Limpar imagens não utilizadas (opcional)
log "Limpando imagens não utilizadas..."
docker image prune -f

# Iniciar novos containers
log "Iniciando novos containers..."
docker compose -f /home/julio/docker-compose.yml up -d

# Aguardar inicialização
log "Aguardando inicialização dos serviços..."
sleep 30

# Verificar se containers estão rodando
log "Verificando containers..."
CONTAINERS_UP=$(docker ps --filter "name=evolution" --format "{{.Names}}" | wc -l)
if [ $CONTAINERS_UP -ge 3 ]; then
    log "✅ $CONTAINERS_UP containers estão rodando!"
else
    error "Apenas $CONTAINERS_UP containers estão rodando (esperado: 3+)"
    exit 1
fi

# Verificar health checks
log "Verificando health checks..."
sleep 60  # Tempo para health checks completarem

HEALTHY_CONTAINERS=$(docker ps --filter "health=healthy" --format "{{.Names}}" | wc -l)
if [ $HEALTHY_CONTAINERS -ge 3 ]; then
    log "✅ $HEALTHY_CONTAINERS containers estão saudáveis!"
else
    warning "Apenas $HEALTHY_CONTAINERS containers estão saudáveis (esperado: 3+)"
fi

# Testar health check script
log "Testando script de health check..."
if /home/julio/health_check.sh; then
    log "✅ Script de health check executado com sucesso!"
else
    warning "Script de health check teve problemas"
fi

# Configurar cron job se não existir
if ! crontab -l | grep -q "health_check.sh"; then
    log "Configurando cron job para health check..."
    (crontab -l ; echo "*/30 * * * * /home/julio/health_check.sh") | crontab -
    log "✅ Cron job configurado!"
fi

log "🎉 DEPLOY CONCLUÍDO COM SUCESSO!"
log "Backup salvo em: $BACKUP_DIR"
log "Para rollback: ./rollback.sh $BACKUP_DIR"

echo ""
echo "📊 STATUS FINAL:"
echo "Containers rodando: $(docker ps --format 'table {{.Names}}\t{{.Status}}')"
echo "Backup em: $BACKUP_DIR"