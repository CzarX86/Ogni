#!/bin/bash
# Script Automático de Deploy Completo - PsicoSecretary VPS
# Executa todo o processo: envio, deploy, verificação

set -e

echo "🚀 PSICOSECRETARY - DEPLOY AUTOMÁTICO"
echo "====================================="
echo "Data: $(date)"
echo ""

# Configurações
VPS_HOST="julio@187.77.35.74"
VPS_PORT="22"
VPS_HOME="/home/julio"

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%H:%M:%S')] ERRO: $1${NC}"
}

warning() {
    echo -e "${YELLOW}[$(date +'%H:%M:%S')] AVISO: $1${NC}"
}

info() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')] INFO: $1${NC}"
}

# Verificar arquivos necessários
check_files() {
    info "Verificando arquivos necessários..."

    required_files=(
        "health_check_production.sh"
        "deploy.sh"
        "rollback.sh"
        "verify_deploy.sh"
        "docker-compose.evolution.yml"
    )

    for file in "${required_files[@]}"; do
        if [ ! -f "$file" ]; then
            error "Arquivo obrigatório não encontrado: $file"
            exit 1
        fi
    done

    log "✅ Todos os arquivos necessários estão presentes"

    # Validação anti-regressão: verificar imagem Docker
    if [ -f "docker-compose.evolution.yml" ]; then
        if grep -q "atendai/evolution-api" "docker-compose.evolution.yml"; then
            error "⛔ DEPLOY BLOQUEADO! docker-compose.evolution.yml usa repo abandonado 'atendai'."
            error "Use 'evoapicloud/evolution-api:vX.Y.Z'. Veja .evolution-version."
            exit 1
        fi
        if grep -q "evolution-api:latest" "docker-compose.evolution.yml"; then
            error "⛔ DEPLOY BLOQUEADO! Tag ':latest' detectada. Use versão pinada (ex: v2.3.7)."
            exit 1
        fi
        log "✅ Validação de imagem Docker passou"
    fi
}

# Testar conexão SSH
test_ssh() {
    info "Testando conexão SSH com VPS..."

    if ssh -p $VPS_PORT -o ConnectTimeout=10 -o StrictHostKeyChecking=no $VPS_HOST "echo 'SSH OK'" 2>/dev/null; then
        log "✅ Conexão SSH estabelecida"
    else
        error "Falha na conexão SSH. Verifique:"
        echo "  - IP correto: 187.77.35.74"
        echo "  - Porta correta: 22"
        echo "  - Chave SSH configurada"
        echo "  - Usuário 'julio' existe na VPS"
        exit 1
    fi
}

# Enviar arquivos
send_files() {
    info "Enviando arquivos para VPS..."

    files_to_send=(
        "health_check_production.sh"
        "deploy.sh"
        "rollback.sh"
        "verify_deploy.sh"
        "docker-compose.evolution.yml"
    )

    for file in "${files_to_send[@]}"; do
        info "Enviando $file..."
        if scp -P $VPS_PORT -o StrictHostKeyChecking=no "$file" "$VPS_HOST:$VPS_HOME/"; then
            log "✅ $file enviado"
        else
            error "Falha ao enviar $file"
            exit 1
        fi
    done

    log "✅ Todos os arquivos enviados"
}

# Executar deploy na VPS
execute_deploy() {
    info "Executando deploy na VPS..."

    # Comando remoto para executar deploy
    remote_cmd="
        cd $VPS_HOME && \
        chmod +x *.sh && \
        cp health_check_production.sh health_check.sh && \
        echo 'Iniciando deploy...' && \
        ./deploy.sh
    "

    if ssh -p $VPS_PORT -o StrictHostKeyChecking=no $VPS_HOST "$remote_cmd"; then
        log "✅ Deploy executado na VPS"
    else
        error "Falha na execução do deploy"
        exit 1
    fi
}

# Verificar deploy
verify_deployment() {
    info "Verificando deploy..."

    # Aguardar um pouco para estabilizar
    sleep 10

    # Verificar containers
    containers_cmd="docker ps --filter 'name=evolution' --format 'table {{.Names}}\t{{.Status}}'"
    info "Status dos containers:"
    ssh -p $VPS_PORT -o StrictHostKeyChecking=no $VPS_HOST "$containers_cmd" || warning "Erro ao verificar containers"

    # Verificar health checks
    health_cmd="docker ps --filter 'health=healthy' --format '{{.Names}}' | wc -l"
    healthy_count=$(ssh -p $VPS_PORT -o StrictHostKeyChecking=no $VPS_HOST "$health_cmd" 2>/dev/null || echo "0")

    if [ "$healthy_count" -ge 3 ]; then
        log "✅ $healthy_count containers saudáveis"
    else
        warning "Apenas $healthy_count containers saudáveis (esperado: 3+)"
    fi

    # Testar API
    api_test="curl -s --max-time 5 http://localhost:8080/ | grep -q 'working' && echo 'OK' || echo 'FAIL'"
    api_status=$(ssh -p $VPS_PORT -o StrictHostKeyChecking=no $VPS_HOST "$api_test" 2>/dev/null || echo "FAIL")

    if [ "$api_status" = "OK" ]; then
        log "✅ Evolution API acessível"
    else
        warning "Evolution API não responde"
    fi
}

# Função principal
main() {
    echo ""
    warning "Este script irá:"
    echo "  1. Verificar arquivos locais"
    echo "  2. Testar conexão SSH"
    echo "  3. Enviar arquivos para VPS"
    echo "  4. Executar deploy completo"
    echo "  5. Verificar funcionamento"
    echo ""
    read -p "Continuar? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log "Deploy cancelado pelo usuário"
        exit 0
    fi

    check_files
    test_ssh
    send_files
    execute_deploy
    verify_deployment

    echo ""
    log "🎉 DEPLOY AUTOMÁTICO CONCLUÍDO!"
    echo ""
    info "📋 PRÓXIMOS PASSOS:"
    echo "  - Aguarde o primeiro WhatsApp de status (até 30min)"
    echo "  - Monitore os logs: ssh $VPS_HOST 'tail -f /home/julio/health_check_*.log'"
    echo "  - Em caso de problemas: ssh $VPS_HOST './rollback.sh [backup_dir]'"
    echo ""
    info "📚 SCRIPTS DISPONÍVEIS NA VPS:"
    echo "  - ./verify_deploy.sh    # Verificar status"
    echo "  - ./rollback.sh         # Rollback de emergência"
    echo "  - ./health_check.sh     # Executar health check manual"
}

# Executar
main "$@"