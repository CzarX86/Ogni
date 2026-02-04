# Runbook Operacional — RorschApp

## 1. Monitoramento e Observabilidade

### Logs

- Utilizar logs estruturados (JSON).
- Rastrear `tenant_id` e `user_id` em todos os requests.

### Métricas Críticas

- **Taxa de Erro Financeiro**: Falhas no processamento de pagamentos ou geração de faturas.
- **Latência de IA**: Tempo de resposta dos modelos Gemini/OpenAI.
- **Envio de Lembretes**: Monitorar taxa de entrega (DBS/Email/WhatsApp).

## 2. Resolução de Falhas Comuns

### Falha no Lembrete D-1

1. Verificar status da fila (Redis/Cloud Tasks).
2. Se falha for geral: Verificar credenciais do integrador (SendGrid/Twilio).
3. Se falha for pontual: Reenviar manualmente pelo admin.

### Erro na Geração de PDF (NFs/Contratos)

1. Verificar serviço de renderização (Puppeteer/Playwright).
2. Limpar cache de templates se houver erro de render.

## 3. Backups e Disaster Recovery

- **Banco de Dados**: Snapshots diários com retenção de 30 dias.
- **Storage**: Versão ativada (Object Versioning) para evitar deleção acidental de NFs.
- **Restore Test**: Realizar teste de restauração em ambiente de staging trimestralmente.
