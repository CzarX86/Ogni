# 🚀 DEPLOY PSICOSECRETARY VPS
## Script de Health Check com Métricas de Memória e CPU

### 📋 O QUE FOI ATUALIZADO:

- ✅ **Health Checks robustos** para PostgreSQL, Redis e Evolution API
- ✅ **Monitoramento de memória** (percentual de uso)
- ✅ **Monitoramento de CPU** (percentual de uso)
- ✅ **Alertas WhatsApp** automáticos
- ✅ **Sistema de backup e rollback**

### 📁 ARQUIVOS CRIADOS:

1. `health_check_production.sh` - Script de monitoramento atualizado
2. `deploy.sh` - Script de deploy automatizado
3. `rollback.sh` - Script de rollback para emergência
4. `verify_deploy.sh` - Verificação pós-deploy
5. `deploy_master.sh` - Orquestrador principal

---

## 🚀 INSTRUÇÕES DE DEPLOY:

### 1. ENVIAR ARQUIVOS PARA VPS:

```bash
# Na sua máquina local:
scp -P 22 health_check_production.sh julio@187.77.35.74:/home/julio/
scp -P 22 deploy.sh julio@187.77.35.74:/home/julio/
scp -P 22 rollback.sh julio@187.77.35.74:/home/julio/
scp -P 22 verify_deploy.sh julio@187.77.35.74:/home/julio/
scp -P 22 deploy_master.sh julio@187.77.35.74:/home/julio/
scp -P 22 docker-compose.evolution.yml julio@187.77.35.74:/home/julio/
```

### 2. NA VPS - EXECUTAR DEPLOY:

```bash
# Conectar na VPS
ssh -p 22 julio@187.77.35.74

# Tornar scripts executáveis
chmod +x deploy.sh rollback.sh verify_deploy.sh deploy_master.sh

# Executar deploy completo
./deploy_master.sh
```

### 3. VERIFICAR FUNCIONAMENTO:

Após o deploy, você deve receber um WhatsApp com o status do sistema.

---

## 🔄 ROLLBACK (EM CASO DE PROBLEMAS):

Se algo der errado, execute o rollback:

```bash
# Listar backups disponíveis
ls -la /home/julio/backup_*

# Executar rollback (substitua pelo diretório correto)
./rollback.sh /home/julio/backup_20260212_143000
```

---

## 📊 O QUE O SISTEMA MONITORA:

### Containers:
- ✅ Evolution API (porta 8080)
- ✅ PostgreSQL (banco de dados)
- ✅ Redis (cache)

### Recursos:
- 📈 **Memória**: Percentual de uso (>90% = alerta)
- 🖥️ **CPU**: Percentual de uso (>90% = alerta)
- 💾 **Disco**: Percentual de uso (>90% = alerta)

### Health Checks:
- 🔍 PostgreSQL: `SELECT 1` query
- 🔍 Redis: Comando `INCR ping`
- 🔍 Evolution API: HTTP requests autenticados

---

## 📱 ALERTAS WHATSAPP:

### Status Diário (OK):
```
✅ Sistema OK
Containers: 3/3
PostgreSQL: HEALTHY ✅
Redis: HEALTHY ✅
Evolution API: HEALTHY ✅
Disco: 45%
Memória: 67%
CPU: 23%
⏰ Wed Feb 12 10:30:00 UTC 2026
```

### Alertas Críticos:
```
🚨 PSICOSECRETARY ALERT 🚨

Memória alta! Uso: 95%
CPU alta! Uso: 92%
⏰ Wed Feb 12 10:30:00 UTC 2026
```

---

## ⏰ CRON JOB:

O sistema configura automaticamente um cron job para executar a cada 30 minutos:

```bash
*/30 * * * * /home/julio/health_check.sh
```

---

## 🛡️ SEGURANÇA:

- ✅ Backups automáticos antes de cada deploy
- ✅ Rollback seguro para versão anterior
- ✅ Verificação de saúde antes de considerar deploy concluído
- ✅ Logs detalhados em `/home/julio/health_check_YYYYMMDD.log`

---

## 🚨 EM CASO DE EMERGÊNCIA:

1. **Execute rollback**: `./rollback.sh [backup_dir]`
2. **Verifique logs**: `tail -f /home/julio/health_check_*.log`
3. **Reinicie manualmente**: `docker-compose restart`
4. **Contate suporte** se necessário

---

## ✅ CHECKLIST PÓS-DEPLOY:

- [ ] Recebeu WhatsApp de status OK?
- [ ] Containers estão rodando? `docker ps`
- [ ] API responde? `curl http://localhost:8080/`
- [ ] Health checks passando? `docker ps --filter "health=healthy"`
- [ ] Cron job ativo? `crontab -l`

**🎉 DEPLOY BEM-SUCEDIDO!**