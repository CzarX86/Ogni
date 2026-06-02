---
status: resolved
trigger: "Na area admin, /admin/integrations, QR code para conectar com Evolution API (WhatsApp) nao aparece, nao carrega, e nao tem botao para solicitar novo QR code (refresh)"
symptoms:
  expected: "QR code deve aparecer na pagina de integracoes para escanear e conectar WhatsApp via Evolution API. Deve haver botao de refresh para gerar novo QR code."
  actual: "QR code nao renderiza, nao carrega. Botao de refresh/gerar QR code nao aparece."
  errors:
    - "Nenhum erro especifico de WhatsApp/Evolution API no console"
  timeline: "Nunca funcionou (primeira vez testando essa funcionalidade)"
  reproduction: "Acessar http://localhost:5173/admin/integrations estando logado como admin"
  auth_state: "Logado com credenciais reais do Supabase (local)"
  backend_state: "Backend rodando na porta 8000"
created: 2026-06-01
updated: 2026-06-01
---

## Current Focus

- hypothesis: "AUTH_WHATSAPP_INSTANCE_NAME env var nao configurada no backend/.env"
- test: "Adicionar AUTH_WHATSAPP_INSTANCE_NAME=ogni-auth ao backend/.env e verificar se o status retorna configured:true"
- expecting: "Apos adicionar a env var, o endpoint /admin/whatsapp/auth-instance/status retorna configured:true, o botao Conectar instancia aparece, e o fluxo de QR code funciona"
- next_action: "apply fix"

## Evidence

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "EVOLUTION_API esta rodando (container docker health, porta 8080)"
  files: ["docker/evolution/.env.evolution"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Frontend AdminIntegrations.vue chama GET /admin/whatsapp/auth-instance/status no mount"
  files: ["frontend/src/views/AdminIntegrations.vue:120-122", "frontend/src/views/AdminIntegrations.vue:128-139"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Backend route em admin.py: get_auth_whatsapp_status() verifica env var AUTH_WHATSAPP_INSTANCE_NAME. Se vazio, retorna configured:false"
  files: ["backend/app/api/admin.py:50-83"]

- timestamp: 2026-06-01T-init
  type: evidence
  detail: "backend/.env NAO possui AUTH_WHATSAPP_INSTANCE_NAME (apenas EVOLUTION_API_URL, EVOLUTION_API_KEY, EVOLUTION_API_KEY_STRICT)"
  files: ["backend/.env"]

- timestamp: 2026-06-01T-init
  type: evidence
  detail: ".env.example define AUTH_WHATSAPP_INSTANCE_NAME= (vazio por default, precisa ser preenchido)"
  files: ["backend/.env.example:25"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Frontend condicional: v-if='isAuthWhatsappConfigured && !isAuthWhatsappConnected' controla visibilidade do botao Conectar. Se configured=false, botao NAO APARECE"
  files: ["frontend/src/views/AdminIntegrations.vue:306"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "QR code placeholder mostra 'QR indisponivel' quando authWhatsappQrCode e null"
  files: ["frontend/src/views/AdminIntegrations.vue:266-268"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Backend auth-instance routes (status, connect, disconnect) estao corretamente incluidos via app.include_router(admin_router) em main.py"
  files: ["backend/app/main.py:49", "backend/app/main.py:262"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Frontend route /admin/integrations esta ativa no router"
  files: ["frontend/src/router/index.ts:117-121"]

- timestamp: 2026-06-01T-init
  type: investigation
  detail: "Endpoint /admin/whatsapp/auth-instance/connect chama whatsapp_service.get_qr_code() que faz GET /instance/connect/{instance_name} na Evolution API. Fluxo completo existe e funciona se env var estiver configurada."
  files: ["backend/app/api/admin.py:86-127", "backend/app/services/whatsapp_service.py:256-258"]

## Eliminated

- Evolution API nao esta rodando: FALSO — container em health, porta 8080.
- Backend route nao esta incluida: FALSO — `from app.api.admin import router` + `app.include_router(admin_router)` ativos.
- Frontend route esta comentada: FALSO — rota ativa no router.
- Erro de permissao (is_owner): DESCARTAVEL — usuario admin logado com credenciais reais Supabase.
- whatsapp_service singleton erro: DESCARTAVEL — service inicializa sem erro mesmo sem env var.
