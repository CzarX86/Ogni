# Runbook Operacional — RorschApp

## 1. Monitoramento e Observabilidade

### Logs

- Utilizar logs estruturados (JSON).
- Rastrear `tenant_id` e `user_id` em todos os requests.

### Métricas Críticas

- **Taxa de Erro Financeiro**: Falhas no processamento de pagamentos ou geração de faturas.
- **Latência de IA**: Tempo de resposta dos modelos Gemini/OpenAI.
- **Envio de Lembretes**: Monitorar taxa de entrega (DBS/Email/WhatsApp).
- **WhatsApp ACK**: acompanhar `sent_pending_ack`, `delivered`, `read`, `retry_scheduled`, `dead_letter`.
- **Webhook Inbound**: volume de eventos recebidos e taxa de erro de assinatura/webhook.

## 2. Resolução de Falhas Comuns

### Falha no Lembrete D-1

1. Verificar status da fila (Redis/Cloud Tasks).
2. Se falha for geral: Verificar credenciais do integrador (SendGrid/Twilio).
3. Se falha for pontual: Reenviar manualmente pelo admin.
4. Checar coleção `whatsapp_messages` para status `retry_scheduled` e `dead_letter`.
5. Verificar coleção `whatsapp_events` para confirmar recebimento de ACK.

### Falha em lembretes de Supervisão (D-1 / H-1)

1. Confirmar se `SUPERVISION_REMINDER_WORKER_ENABLED=1`.
2. Validar intervalo do worker (`SUPERVISION_REMINDER_INTERVAL_MINUTES`, padrão 5 min).
3. Verificar `AUTH_WHATSAPP_INSTANCE_NAME` configurado para envio central.
4. Inspecionar coleção `supervision_sessions`:
   - `status` deve estar `scheduled`.
   - `reminders.d1.status` e `reminders.h1.status` devem estar `pending` antes do disparo.
5. Se necessário, disparar processamento manual (owner):
   - `POST /supervision/reminders/process-due?limit=120`
6. Se WhatsApp falhar, confirmar fallback em `clinic_notifications` com tipo `supervision_session_update`.

### Falha no Webhook WhatsApp

1. Verificar se `WEBHOOK_GLOBAL_ENABLED` está ativo na Evolution.
2. Confirmar URL `/webhooks/evolution` acessível externamente.
3. Se `EVOLUTION_WEBHOOK_SECRET` estiver configurado, validar assinatura enviada.
4. Reprocessar mensagens em `retry_scheduled` após estabilização do webhook.

### Erro na Geração de PDF (NFs/Contratos)

1. Verificar serviço de renderização (Puppeteer/Playwright).
2. Limpar cache de templates se houver erro de render.

## 3. Backups e Disaster Recovery

- **Banco de Dados**: Snapshots diários com retenção de 30 dias.
- **Storage**: Versão ativada (Object Versioning) para evitar deleção acidental de NFs.
- **Restore Test**: Realizar teste de restauração em ambiente de staging trimestralmente.
