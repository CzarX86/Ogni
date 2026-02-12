# Checklist E2E Manual — Supervisão 1.1

## Pré-requisitos

1. Backend com variáveis mínimas:
   - `AUTH_WHATSAPP_INSTANCE_NAME`
   - `SUPERVISION_REMINDER_WORKER_ENABLED=1`
   - `SUPERVISION_REMINDER_INTERVAL_MINUTES=5`
2. Dois usuários psicólogos ativos (A e B).
3. Conexão WhatsApp funcional no ambiente (ou validar fallback in-app).

## Fluxo principal

1. Usuário A abre `/supervision` e ativa perfil de supervisor com consentimento.
2. Usuário B abre `/supervision`, localiza A no catálogo e cria solicitação anonimizada.
3. Usuário A abre solicitação recebida e responde no chat.
4. Usuário B propõe horário `free`/`flexible`.
5. Usuário A confirma horário com `external_meeting_link`.
6. Verificar:
   - sessão criada em `supervision_sessions`
   - solicitação em `scheduled`
   - mensagens enviadas via WhatsApp ou fallback em `clinic_notifications`

## Validações obrigatórias

1. Envio com PII deve falhar (`email`, `telefone`, `cpf/cnpj`).
2. Horário `blocked` sem unlock deve falhar.
3. Horário `blocked` com unlock deve confirmar se não houver conflito.
4. Conflito com appointment existente deve falhar.
5. Endpoint manual de lembrete (owner) deve funcionar:
   - `POST /supervision/reminders/process-due?limit=120`

## Evidências recomendadas

1. Print da tela com solicitação em `scheduled`.
2. Print de confirmação WhatsApp (ou notificação in-app de fallback).
3. Snapshot dos docs em Firestore: `supervision_requests`, `supervision_sessions`, `clinic_notifications`.
