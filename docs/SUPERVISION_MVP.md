# Supervisao MVP 1.1

## Objetivo

Habilitar supervisao entre psicologos clientes da plataforma em um fluxo completo in-app:

1. Catalogo de supervisores ativos.
2. Solicitacao estruturada e anonimizada.
3. Chat por solicitacao.
4. Negociacao e confirmacao de horario.
5. Sessao com link externo.
6. Confirmacao e lembretes via WhatsApp com fallback in-app.

## Regras centrais

1. Autoativacao: psicologo ativa o proprio perfil de supervisor.
2. Perfil ativo exige consentimento explicito de visibilidade.
3. Formulario detalhado: especialidades, abordagens, formacao, experiencias e bio.
4. Prefill com assistente IA: preenche campos com base no perfil existente.
5. Caso clinico deve ser estruturado e anonimizado.
6. Bloqueio de PII: email, telefone, CPF e CNPJ nao sao permitidos no payload.

## Regras de horario

1. Nao ha pre-cadastro de blocos exclusivos para supervisao.
2. Base automatica da negociacao: slots `free` e `flexible` da agenda atual do supervisor.
3. Slot `blocked` so pode ser usado se o supervisor liberar manualmente dentro da solicitacao.
4. Liberacao manual vale apenas para a solicitacao corrente.
5. Confirmacao valida conflito com `appointments` e `supervision_sessions`.

## WhatsApp e calendario

1. O provider atual envia texto (`sendText`), sem evento nativo.
2. O "evento" e entregue como link Google Calendar (deep link).
3. Disparos previstos:
   - `immediate`: ao confirmar a sessao.
   - `d1`: 24h antes.
   - `h1`: 1h antes.
4. Falha de WhatsApp gera fallback em `clinic_notifications`.

## Colecoes Firestore

1. `supervision_profiles`
2. `supervision_requests`
3. `supervision_requests/{id}/messages`
4. `supervision_sessions`
5. `supervision_events`

## Endpoints

1. `GET /supervision/profile/me`
2. `POST /supervision/profile/me`
3. `POST /supervision/profile/me/prefill`
4. `GET /supervision/supervisors`
5. `POST /supervision/requests`
6. `GET /supervision/requests`
7. `GET /supervision/requests/{request_id}`
8. `POST /supervision/requests/{request_id}/messages`
9. `GET /supervision/requests/{request_id}/messages`
10. `POST /supervision/requests/{request_id}/propose-slot`
11. `POST /supervision/requests/{request_id}/unlock-blocked-slot`
12. `POST /supervision/requests/{request_id}/confirm-slot`
13. `PATCH /supervision/requests/{request_id}/status`
14. `POST /supervision/sessions/{session_id}/whatsapp-notify`
15. `POST /supervision/reminders/process-due` (owner; operação manual)

## Limites do MVP

1. Sem pagamento no app.
2. Sem anexos no chat.
3. Sem videochamada nativa.
4. Sem avaliacao publica de supervisores.
