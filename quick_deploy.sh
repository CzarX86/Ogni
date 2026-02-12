#!/bin/bash
# Deploy Não-Interativo - Execute com: ./quick_deploy.sh

set -e

echo "🚀 DEPLOY RÁPIDO - PSICOSECRETARY"
echo "=================================="

# Configurações
VPS_HOST="julio@187.77.35.74"
VPS_PORT="22"
VPS_HOME="/home/julio"

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"; }
error() { echo -e "${RED}[$(date +'%H:%M:%S')] ERRO: $1${NC}"; }

# 1. Enviar arquivos
log "Enviando arquivos..."
scp -P $VPS_PORT health_check_production.sh $VPS_HOST:$VPS_HOME/health_check.sh
scp -P $VPS_PORT deploy.sh $VPS_HOST:$VPS_HOME/
scp -P $VPS_PORT rollback.sh $VPS_HOST:$VPS_HOME/
scp -P $VPS_PORT verify_deploy.sh $VPS_HOST:$VPS_HOME/
scp -P $VPS_PORT docker-compose.evolution.yml $VPS_HOST:$VPS_HOME/

# 2. Executar deploy
log "Executando deploy..."
ssh -p $VPS_PORT $VPS_HOST "
    cd $VPS_HOME
    chmod +x *.sh
    ./deploy.sh
"

log "✅ DEPLOY CONCLUÍDO!"
echo ""
echo "🔍 Para verificar: ssh -p 22 $VPS_HOST './verify_deploy.sh'"
echo "🔄 Para rollback: ssh -p 22 $VPS_HOST './rollback.sh [backup_dir]'"