# 🧪 Teste Local da Evolution API com OrbStack

Este guia permite testar a Evolution API localmente no macOS usando OrbStack antes de fazer deploy na VPS.

## 📋 Pré-requisitos

1. **OrbStack instalado** - [Download aqui](https://orbstack.dev/)
2. **Docker CLI** funcionando via OrbStack

## 🚀 Como testar

### 1. Iniciar teste automático
```bash
./test-local.sh
```

Este script irá:
- ✅ Verificar se Docker/OrbStack está funcionando
- ✅ Parar containers existentes
- ✅ Subir Evolution API + PostgreSQL + Redis
- ✅ Executar health checks automáticos
- ✅ Mostrar status e URLs de acesso

### 2. Teste manual (se preferir)
```bash
# Subir serviços
docker-compose -f docker-compose.local.yml up -d

# Verificar status
docker-compose -f docker-compose.local.yml ps

# Ver logs
docker-compose -f docker-compose.local.yml logs -f evolution-api
```

## 🔧 Configurações de Teste

- **URL da API**: `http://localhost:8080`
- **API Key**: `test_key_2026`
- **PostgreSQL**: Porta interna 5432
- **Redis**: Porta interna 6379

## � Como parar

```bash
# Parar e remover containers
docker-compose -f docker-compose.local.yml down

# Parar e remover volumes (dados)
docker-compose -f docker-compose.local.yml down -v
```

## � Health Checks

O script testa automaticamente:
- ✅ PostgreSQL connectivity
- ✅ Redis connectivity
- ✅ Evolution API responsiveness
- ✅ Container health status

## 📊 Diferenças do Ambiente de Produção

| Aspecto | Local | Produção (VPS) |
|---------|-------|----------------|
| **API Key** | `test_key_2026` | `psico_admin_key_2026_x7y9` |
| **Containers** | `*_local` | `evolution_*` |
| **Restart** | `unless-stopped` | `always` |
| **Volumes** | Isolados | Persistentes |
| **Portas** | Locais | Externas (8080) |

## 🐛 Troubleshooting

### API não responde
```bash
# Verificar logs detalhados
docker-compose -f docker-compose.local.yml logs evolution-api

# Verificar conectividade
curl http://localhost:8080/
```

### Containers não sobem
```bash
# Limpar tudo e tentar novamente
docker-compose -f docker-compose.local.yml down -v
docker system prune -f
./test-local.sh
```

### Portas ocupadas
```bash
# Verificar portas
lsof -i :8080

# Mudar porta no docker-compose.local.yml se necessário
```

## � Próximos Passos

Após testar localmente:
1. ✅ Validar funcionalidades desejadas
2. ✅ Testar cenários de erro
3. ✅ Fazer ajustes necessários
4. 🚀 Deploy na VPS com confiança

---

**� Dica**: Use este ambiente para testar novas versões da Evolution API antes do deploy em produção!