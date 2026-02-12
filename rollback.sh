#!/bin/bash
# Script de Rollback - PsicoSecretary VPS
# Restaura versão anterior do sistema

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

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

# Verificar se backup foi especificado
if [ $# -eq 0 ]; then
    error "Uso: $0 <diretorio_backup>"
    echo "Exemplo: $0 /home/julio/backup_20260212_143000"
    echo ""
    echo "Backups disponíveis:"
    ls -la /home/julio/backup_* 2>/dev/null | head -10 || echo "Nenhum backup encontrado"
    exit 1
fi

BACKUP_DIR="$1"

if [ ! -d "$BACKUP_DIR" ]; then
    error "Diretório de backup não encontrado: $BACKUP_DIR"
    exit 1
fi

echo "🔄 INICIANDO ROLLBACK - $(date)"
echo "================================="
warning "Isso irá reverter o sistema para a versão anterior!"
echo "Backup: $BACKUP_DIR"
echo ""

read -p "Tem certeza que deseja continuar? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    log "Rollback cancelado pelo usuário"
    exit 0
fi

# Parar containers atuais
log "Parando containers atuais..."
docker compose -f /home/julio/docker-compose.yml down || warning "Erro ao parar containers"

# Restaurar arquivos do backup
log "Restaurando arquivos do backup..."

if [ -f "$BACKUP_DIR/docker-compose.yml" ]; then
    cp "$BACKUP_DIR/docker-compose.yml" /home/julio/docker-compose.yml
    log "✅ docker-compose.yml restaurado"
fi

if [ -f "$BACKUP_DIR/health_check.sh" ]; then
    cp "$BACKUP_DIR/health_check.sh" /home/julio/health_check.sh
    chmod +x /home/julio/health_check.sh
    log "✅ health_check.sh restaurado"
fi

if [ -f "$BACKUP_DIR/docker-compose.evolution.yml" ]; then
    cp "$BACKUP_DIR/docker-compose.evolution.yml" /home/julio/
    log "✅ docker-compose.evolution.yml restaurado"
fi

# Restaurar cron se existir
if [ -f "$BACKUP_DIR/cron_backup" ]; then
    cp "$BACKUP_DIR/cron_backup" /var/spool/cron/crontabs/julio
    log "✅ Configuração do cron restaurada"
fi

# Iniciar containers antigos
log "Iniciando containers da versão anterior..."
docker compose -f /home/julio/docker-compose.yml up -d

# Aguardar inicialização
log "Aguardando inicialização..."
sleep 30

# Verificar se containers estão rodando
log "Verificando containers..."
CONTAINERS_UP=$(docker ps --filter "name=evolution" --format "{{.Names}}" | wc -l)
if [ $CONTAINERS_UP -ge 3 ]; then
    log "✅ $CONTAINERS_UP containers estão rodando!"
else
    error "Apenas $CONTAINERS_UP containers estão rodando (esperado: 3+)"
fi

# Testar health check
log "Testando health check..."
if /home/julio/health_check.sh 2>/dev/null; then
    log "✅ Health check funcionando!"
else
    warning "Health check teve problemas (pode ser normal durante rollback)"
fi

log "🎉 ROLLBACK CONCLUÍDO!"
log "Sistema restaurado para versão anterior"
log "Backup usado: $BACKUP_DIR"

echo ""
echo "📊 STATUS APÓS ROLLBACK:"
echo "Containers rodando: $(docker ps --format 'table {{.Names}}\t{{.Status}}')"