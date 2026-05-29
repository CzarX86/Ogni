---
phase: 4
slug: migracao-funcionalidades-existentes
status: approved
reviewed_at: 2026-05-29
shadcn_initialized: true
preset: shadcn-vue (new-york, neutral base, CSS variables)
created: 2026-05-29
---

# Phase 4 -- Migracao de Funcionalidades Existentes: UI Design Contract

> Visual and interaction contract for frontend adaptation during the Firebase-to-Supabase migration. Phase 4 does NOT create new views from scratch; it adapts existing views (Records, SupervisionHub, Finance, PatientInvitation, Assistant components) to use Supabase-backed APIs, adds pgvector-powered semantic search to clinical notes, and wires AI agent assistant interactions.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | shadcn-vue |
| Preset | new-york, neutral base color, CSS variables enabled |
| Component library | reka-ui (radix-vue port) |
| Icon library | lucide-vue-next |
| Font | SF Pro Display / Inter / system-ui (declared as `--font-ios` in style.css) |

**Source:** Pre-populated from `components.json` (shadcn-vue schema), `style.css` theme block, and confirmed by existing component inventory.

---

## Spacing Scale

The project uses a density-variable system. Default mode is **comfortable** (`--density-spacing-comfortable: 0.24rem`).

| Token | Value (comfortable) | Usage in Phase 4 |
|-------|---------------------|------------------|
| xs | 4px (calc(var(--spacing) * 1)) | Icon gaps in clinical notes toolbar, inline status badges |
| sm | 8px (calc(var(--spacing) * 2)) | Compact element spacing: note metadata, supervisor tags, expense row gutters |
| md | 16px (calc(var(--spacing) * 4)) | Default element spacing: card padding (`--app-card-padding: 1rem`), form field gaps |
| lg | 24px (calc(var(--spacing) * 6)) | Section padding: between note cards, between request list items |
| xl | 32px (calc(var(--spacing) * 8)) | Layout gaps: between header and content (`--app-page-gap: 1.5rem` increased to 2rem for semantic search panels) |
| 2xl | 48px (calc(var(--spacing) * 12)) | Major section breaks: between feature areas in Finance, between chat and notes in Assistant |
| 3xl | 64px (calc(var(--spacing) * 16)) | Page-level spacing: page bottom padding |

**Exceptions:**
- Touch targets (icon buttons): minimum 44x44px per iOS HIG. Override via `min-h-[44px] min-w-[44px]` on icon-only controls.
- Semantic search result items: use 12px top/bottom padding for dense preview list (`py-3`).
- Recurring expense inline rows: use 8px vertical padding (`py-2`) for dense table-like layout while maintaining 4px grid alignment.

**Source:** Pre-populated from `style.css` density tokens. Values confirmed by existing component usage (button height `h-10` = 40px, card padding `1rem` = 16px).

---

## Typography

Two weights only: 400 (regular) for body and label text, 600 (semibold) for headings and display. This keeps the visual hierarchy clean without excessive weight variation.

| Role | Size | Weight | Line Height | Usage in Phase 4 |
|------|------|--------|-------------|------------------|
| Body | 16px (1rem) | 400 (regular) | 1.5 | Clinical note body text, supervision request descriptions, expense descriptions, invitation instructions |
| Label | 14px (0.875rem) | 400 (regular) | 1.4 | Form labels, table headers, note metadata (date, type, patient name), tag chips, metric values |
| Heading | 24px (1.5rem) | 600 (semibold) | 1.1 | Feature section titles (e.g. "Notas de Evolucao", "Supervisao", "Despesas Recorrentes") |
| Display | 30px (1.875rem) | 600 (semibold) | 1.1 | Page-level titles (e.g. "Prontuario", "Financeiro"). Uses `--app-title-size` token |

**Special case -- note excerpt previews in search results:** 14px at weight 400, line-height 1.4, with `line-clamp-3` truncation. Matches label size but with regular weight for readability.

**Source:** Pre-populated from `style.css` (`--app-title-size: 1.875rem`, `--app-subtitle-size: 0.875rem`, `--font-ios`). Heading and body sizes are standard shadcn defaults confirmed by existing views. Font weights reduced to 2 (400 + 600) per UI checker finding.

---

## Color

| Role | Value | Usage in Phase 4 |
|------|-------|------------------|
| Dominant (60%) | `#fdf6e3` (paper) | Main page backgrounds, full-page views, side panels |
| Secondary (30%) | `#f5eed9` (paper-darker) | Card surfaces, sidebar, nav, hover states on list items, input backgrounds |
| Accent (10%) | `oklch(0.205 0 0)` (primary) | **Reserved for:** Primary action buttons (salvar nota, confirmar presenca, enviar convite), active tab indicators, interactive links, semantic relevance score badges, AI-suggested text highlights |
| Destructive | `oklch(0.577 0.245 27.325)` | **Reserved exclusively for:** Excluir nota / remover despesa / revogar convite / cancelar solicitacao de supervisao |

**Semantic colors for clinical notes:**
- `--chart-1` through `--chart-5` are available for urgency/severity badges, note type indicators, supervision status pills. No fixed mapping -- executor may assign by context.

**Surface pattern for Phase 4:**
- Page backgrounds: `bg-paper` (dominant)
- Card containers: `.app-card` or `.neu-card` with neumorphic shadow and paper background
- Input fields: `.neu-input` or `app-input` with inset shadow on paper-darker background
- Dialog/modal overlays: `.app-dialog` with neumorphic shadow on paper

**Source:** Pre-populated from `style.css` theme block and existing view usage. Accent reservation derived from shadcn `--primary` token usage pattern across existing views.

---

## Component Inventory

The following components already exist and will be reused or minimally adapted. NO new shadcn UI primitives need to be added unless the executor identifies a gap during implementation.

| Feature Area | Existing Components | Status | Adaptation Needed |
|-------------|-------------------|--------|------------------|
| Records | Records.vue, Card, Input, Button, Spinner | Exists | Add semantic search bar + pgvector results display |
| Supervision | SupervisionHub.vue, RequestsBoard, SupervisorCatalog, SupervisionProfileForm | Exists | Connect to new Supabase-backed endpoints (no UI refactor per D-02) |
| Finance | Finance.vue, OwnerFinanceDashboard, PatientFinanceDashboard, PaymentHistory, BillingSummary | Exists | Connect to new Supabase-backed endpoints (no UI refactor per D-02). Confirm recurring expense row editing pattern works |
| Invitations | PatientInvitation.vue, Avatar, Spinner, sonner | Exists | Connect to new invitation API endpoints. Minor polish: loading states, error handling |
| AI Assistant | AIAuthorizationModal, ChatWidget, AICounter, useAssistant, useAssistantSheet, orb/visuals | Exists | Wire AI tool calls to migrated backend endpoints. Add "AI-suggested" highlight pattern for clinical notes |

---

## Interaction Patterns (New or Modified for Phase 4)

### 1. Semantic Search for Clinical Notes (Records.vue)

**Primary visual anchor for this phase.** The semantic search bar is the most consequential new interaction in Phase 4. It sits at the top of Records.vue, above the default notes list, and drives the pgvector-powered query experience.

**Pattern:** Type-ahead search with debounced pgvector query.

- Search input is the primary visual anchor: prominent placement at the top of Records.vue, full-width within the content area, with a search icon (lucide `Search`) inside the input. All icon-only buttons in the search area (and across Phase 4 views) MUST carry an `aria-label` attribute (e.g., `aria-label="Buscar"` on the search icon, `aria-label="Fechar"` on close buttons, `aria-label="Limpar busca"` on the clear button).
- User types in search input (min 2 characters)
- 300ms debounce before query fires to `/patients/evolution-notes/search?q={term}`
- Results stream in as a list of note cards with relevance indicator
- Each result card shows: note excerpt (line-clamp-3), patient name, date, note type badge, relevance score (optional: subtle progress bar or chip)
- Clicking a result opens the full note in a detail panel (or navigates to PatientDetails)
- Clearing the search input restores the default "all notes" list

**States:**
- **Loading:** Spinner overlay on results area. Search input remains active.
- **Empty (no query):** Subtle hint text: "Digite para buscar em todas as notas clinicas"
- **Empty (query, no results):** "Nenhuma nota encontrada para \"{term}\". Tente outros termos."
- **Error:** "Erro ao buscar notas. Verifique sua conexao e tente novamente."
- **Relevance badge:** Small chip showing "80% relevante" opacity 0.6, positioned top-right of result card

**Accessibility convention for icon-only buttons (applies to entire phase):**
All icon-only buttons MUST include an `aria-label` attribute describing the action. Examples:
- Search button: `aria-label="Buscar"`
- Clear search: `aria-label="Limpar busca"`
- Close modal/dialog: `aria-label="Fechar"`
- Delete action: `aria-label="Excluir {item name}"`
- Edit action: `aria-label="Editar {item name}"`

### 2. AI Agent Assistant Integration

**Pattern:** The existing ChatWidget (bottom-right floating button) opens a sheet that can interact with AI agents. Phase 4 wires this to the migrated backend.

- AI-suggested text in clinical notes editor: highlight with `bg-emerald-50/50 dark:bg-emerald-900/20` and a small "IA" badge (`<Badge variant="outline" class="text-[10px]">IA</Badge>`)
- User can accept (click) or dismiss (click away / Escape) AI suggestions
- AI authorization flow: `AIAuthorizationModal` prompts user before AI agents access clinical data (already exists, may need updated copy)
- ChatWidget sends messages to migrated `/agents/chat` endpoint

### 3. Recurring Expenses Inline Editing (Finance.vue)

**Pattern:** Already exists as inline row editing. Confirm the pattern for Phase 4:

- Each recurring expense row shows: description, recurrence period, amount/percentage, due day
- Click expense row to enter edit mode (inline, not modal)
- Save button sends PATCH to migrated endpoint
- Cancel button reverts to original data
- "Nova despesa" button at bottom of list adds a blank editable row
- Recurring expense rows use 8px vertical padding (`py-2`) to maintain 4px grid alignment while keeping a dense layout.

**States:**
- **Loading:** Row shows skeleton placeholder
- **Saving:** Row disabled, spinner on save button
- **Error:** red border on the failed field, toast message: "Erro ao salvar despesa. Tente novamente."
- **Delete:** Confirmation dialog: "Tem certeza que deseja excluir esta despesa recorrente? Esta acao nao pode ser desfeita." Confirm button: destructive variant.

### 4. Supervision Messaging

**Pattern:** Already exists in SupervisionHub.vue. Phase 4 connects to migrated endpoints.

- No visual changes to message thread, request board, or supervisor catalog
- Existing "Nova solicitacao" form maintains same fields
- Slot scheduling (date/time picker) maintains existing Calendar-based pattern

---

## Copywriting Contract

All copy must be in Brazilian Portuguese (pt-BR). This is a clinical psychology management system for Brazilian psychologists.

| Element | Copy | Context |
|---------|------|---------|
| Primary CTA (Records) | "Nova Nota de Evolucao" | Button to create clinical note |
| Primary CTA (Supervision) | "Nova Solicitacao" | Button to create supervision request |
| Primary CTA (Finance) | "Nova Despesa" | Button to add recurring expense |
| Primary CTA (Invitations) | "Convidar Paciente" | Button to create invitation |
| Empty state heading (Records) | "Nenhuma nota de evolucao encontrada" | No clinical notes exist yet |
| Empty state body (Records) | "As notas clinicas aparecerao aqui apos o registro de sessoes. Use a busca semantica para encontrar informacoes especificas rapidamente." | Hint text with next step |
| Empty state heading (Supervision) | "Nenhuma solicitacao de supervisao" | No supervision requests yet |
| Empty state body (Supervision) | "Crie sua primeira solicitacao para encontrar um supervisor ou responder a pedidos recebidos." | Call to action |
| Empty state heading (Finance - despesas) | "Nenhuma despesa recorrente cadastrada" | No recurring expenses |
| Empty state body (Finance - despesas) | "Adicione despesas como aluguel, ferramentas e impostos para calcular o lucro liquido automaticamente." | Call to action with benefit |
| Empty state heading (Invitations) | "Nenhum convite ativo" | No pending invitations |
| Empty state body (Invitations) | "Convide pacientes para acessar o portal e gerenciar seus agendamentos e financeiro." | Call to action |
| Error state (generic) | "Algo deu errado. Tente novamente ou contate o suporte se o problema persistir." | Generic error fallback |
| Error state (search) | "Erro ao buscar notas. Verifique sua conexao e tente novamente." | Search-specific error |
| Destructive confirmation (delete note) | "Excluir Nota": "Tem certeza que deseja excluir esta nota de evolucao? Esta acao nao pode ser desfeita." | Delete clinical note |
| Destructive confirmation (delete expense) | "Excluir Despesa": "Tem certeza que deseja excluir esta despesa recorrente?" | Delete recurring expense |
| Destructive confirmation (revoke invitation) | "Revogar Convite": "O paciente nao podera mais acessar o portal com este convite." | Revoke patient invitation |
| Destructive confirmation (cancel supervision) | "Cancelar Solicitacao": "A solicitacao de supervisao sera cancelada e notificara o supervisor." | Cancel supervision request |
| AI authorization prompt heading | "Acesso ao Prontuario pelo Assistente IA" | Modal title for AI data access |
| AI authorization prompt body | "O assistente IA precisa acessar as notas de evolucao para gerar resumos pre-consulta e identificar padroes clinicos. Permite?" | Description + permission question |
| Semantic search placeholder | "Buscar em notas clinicas por palavra-chave..." | Search input placeholder |
| Semantic search hint | "Digite para buscar em todas as notas clinicas" | Hint when search input is empty |

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn-vue official | Button, Card, Input, Label, Textarea, Select, Dialog, Sheet, Badge, Avatar, Spinner, Tabs, Table, Separator, Sonner, Switch, Calendar, Popover, HoverCard, DropdownMenu | not required (official registry, existing install) |
| Third-party | Nenhum | not applicable |

**Note on existing components:** The project also uses custom components outside the shadcn-vue registry (MagneticTooltip, VoiceDictationInput, orb visuals, neu utility classes). These are project-specific and NOT from any third-party registry. No registry safety gate needed.

---

## Checklist: What Phase 4 Frontend Work Maps To

| Feature | Frontend File(s) | Change Type |
|---------|-----------------|-------------|
| Clinical Notes (pgvector) | `Records.vue`, (new) `useRecords.ts` composable | Add semantic search UI + pgvector query integration |
| Recurring Expenses | `Finance.vue` | Connect to new endpoints; confirm inline editing works with Supabase |
| Financial Records | `Finance.vue`, `OwnerFinanceDashboard.vue` | Connect existing components to migrated endpoints |
| Supervision | `SupervisionHub.vue`, `RequestsBoard.vue`, `SupervisorCatalog.vue`, `SupervisionProfileForm.vue` | Connect to migrated endpoints (no UI refactor per D-02) |
| Invitation System | `PatientInvitation.vue` | Connect to new invitation endpoints |
| AI Agent Tools | `ChatWidget.vue`, `useAssistant.ts`, `AIAuthorizationModal.vue`, `AICounter.vue` | Wire tool calls to migrated backend; add AI-suggested text highlight pattern |

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending
