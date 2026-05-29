---
phase: 3-mensageria-whatsapp
plan: 05
subsystem: frontend
tags:
  - component
  - chat
  - templates
  - settings
  - whatsapp
depends_on:
  - 03-04
provides:
  - PatientChat.vue
  - MessageTemplateEditor.vue
  - WhatsAppNotificationToggles.vue
affects:
  - frontend/src/views/PatientDetails.vue
  - frontend/src/views/Settings.vue
tech-stack:
  added: []
  patterns:
    - "Componentes de settings usam composables diretamente sem props"
    - "Auto-save via updateSetting() com toast feedback"
    - "Preview ao vivo com dados mock substituindo placeholders"
    - "Protecao de templates padrao com tooltip no botao Excluir"
key-files:
  created:
    - frontend/src/components/settings/MessageTemplateEditor.vue
    - frontend/src/components/settings/WhatsAppNotificationToggles.vue
  modified:
    - frontend/src/views/PatientDetails.vue
    - frontend/src/views/Settings.vue
decisions:
  - "Chat tab inserido entre Acompanhamentos e Financeiro no PatientDetails"
  - "Settings WhatsApp section: Connection manager -> Toggles -> Templates, separados por Separator"
  - "Delete dialog usa Dialog do shadcn-vue com DialogClose para cancelar"
  - "MessageTemplateEditor com edicao inline expandida (nao accordion ou modal)"
  - "Trigger moment select usa atalho autocomplete vazio (modelValue direto sem watcher)"
metrics:
  duration: null
  completed: "2026-05-29"
---

# Phase 3 Plan 5: Mensageria WhatsApp — Componentes de UI e Integracao

**One-liner:** Criacao de MessageTemplateEditor.vue e WhatsAppNotificationToggles.vue e integracao nas views PatientDetails.vue (Chat tab) e Settings.vue (secao WhatsApp).

## Tasks

| # | Task | Commit | Files |
|---|------|--------|-------|
| 1 | PatientChat.vue | (pre-existing) | frontend/src/components/patient/PatientChat.vue |
| 2 | MessageTemplateEditor.vue + WhatsAppNotificationToggles.vue | `7472fa55` | frontend/src/components/settings/MessageTemplateEditor.vue, frontend/src/components/settings/WhatsAppNotificationToggles.vue |
| 3 | Integrate into PatientDetails.vue and Settings.vue | `bb4d6944` | frontend/src/views/PatientDetails.vue, frontend/src/views/Settings.vue |

## Deliverables

### PatientChat.vue (Task 1 — pre-existing)
- 194 linhas, chat inline completo com todos os estados
- Polling 15s via useChat(), auto-scroll, paginacao scroll-to-top
- Status icons: Check (sent), CheckCheck (delivered), CheckCheck azul (read), XCircle (failed)
- Enter send, Shift+Enter newline

### MessageTemplateEditor.vue (Task 2 — created)
- 427 linhas
- Lista de templates em Cards com Badge de event_type
- Edicao inline expandida com Textarea, live preview com dados mock, Select para event_type
- CRUD completo: salvar, duplicar, excluir (com confirmacao Dialog)
- Protecao de templates padrao: confirmacao, lembrete_24h, lembrete_1h, boas_vindas, lembrete_pagamento
  - Botao Excluir desabilitado com cursor-not-allowed e tooltip `title` attribute
- Preview ao vivo substitui {paciente} -> Maria Silva, {data} -> 28/05/2026, etc.
- Placeholders desconhecidos renderizados como estao
- Estados: loading (Spinner), error (com retry), empty

### WhatsAppNotificationToggles.vue (Task 2 — created)
- 152 linhas
- 3 toggles Switch: Confirmacoes automaticas, Lembretes 24h, Lembretes 1h
- Select para trigger moment: Agendar paciente / Confirmar consulta / Ambos
- Auto-save via updateSetting() com toast de sucesso/erro
- Loading state com Spinner, estado de saving com indicador inline
- Segue o padding e estilo visual de WhatsappSettings.vue (app-card-soft)

### PatientDetails.vue (Task 3 — modified)
- Chat tab `{ id: 'chat', label: 'Chat', icon: '💬' }` inserido entre Acompanhamentos e Financeiro
- Renderiza `PatientChat` com `:patient-id` e `:patient-name` do escopo existente
- Card com `p-0 overflow-hidden` e min-height 400px para layout consistente

### Settings.vue (Task 3 — modified)
- Secao WhatsApp expandida: WhatsappSettings + Separator + WhatsAppNotificationToggles + Separator + MessageTemplateEditor
- Container com `space-y-6` para espaçamento vertical
- Separator ja importado no componente, nenhum import adicional necessario

## Deviations from Plan

Nenhum desvio. O plano foi executado exatamente como especificado.

## Auth Gates

Nenhum gate de autenticacao encontrado durante a execucao.

## Known Stubs

- **WhatsAppNotificationToggles.vue:** usa valores default do useWhatsAppSettings (confirmations_enabled=true, reminders_24h_enabled=true, reminders_1h_enabled=false, trigger_moment=ambos) ate que o backend seja conectado. Estes serao sobrescritos na primeira chamada fetchSettings().
- **MessageTemplateEditor.vue:** preview mostra "O preview sera exibido aqui com dados de exemplo." quando o textarea esta vazio — comportamento intencional por contrato de copys.
- **PatientChat.vue:** `connectionLost` permanece `false` (sem logica de deteccao de conexao perdida implementada) — banner de conexao perdida nao aparece.

## Threat Flags

Nenhum — os componentes criados usam Vue interpolation `{{ }}` para todo conteudo, prevenindo XSS (T-03-14, T-03-16 mitigados). Nenhum novo endpoint de rede, caminho de autenticacao ou schema foi introduzido.

## Self-Check: PASSED

- [x] frontend/src/components/settings/MessageTemplateEditor.vue — 427 lines, exists
- [x] frontend/src/components/settings/WhatsAppNotificationToggles.vue — 152 lines, exists
- [x] frontend/src/views/PatientDetails.vue — Chat tab and PatientChat import present
- [x] frontend/src/views/Settings.vue — MessageTemplateEditor and WhatsAppNotificationToggles imported and rendered
- [x] Commit `7472fa55` exists
- [x] Commit `bb4d6944` exists
