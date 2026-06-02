# 🎨 Ogni "Soft Modern" Design System
## *Fonte Única de Verdade (Single Source of Truth)*

Este documento unifica e consolida todas as especificações de design, variáveis do Tailwind v4, utilitários físicos (Neumorfismo e Glassmorfismo) e ferramentas de compliance do Ogni (PsicoSecretary). Toda alteração ou criação de UI deve obrigatoriamente aderir a este sistema para manter a experiência de usuário premium e consistente.

---

## 🏛️ 1. Arquitetura e Decisão Técnica (Tailwind v4)

O Ogni adota o **Tailwind CSS v4** integrado diretamente no arquivo `frontend/src/style.css` sob a diretiva `@theme`. 

> [!IMPORTANT]
> **Tailwind v4 CSS-First configuration:** Não existe arquivo `tailwind.config.js`. Todas as extensões de tema, tokens e classes utilitárias são mapeadas diretamente para variáveis CSS nativas dentro do bloco `@theme`. Isso permite a injeção dinâmica de preferências em tempo de execução (ex: troca de densidade da interface via atributo `:root[data-ui-density]`).

---

## 🎨 2. Paleta de Cores e Tokens Semânticos

A paleta é projetada para ser acolhedora, com tons quentes inspirados no estilo editorial ("Warm Paper") e sinalizações clínicas claras de status.

### A. Paleta Base ("Warm Paper")
| Nome do Token | Valor Hex | Variável CSS | Classe Tailwind | Uso Principal |
| :--- | :--- | :--- | :--- | :--- |
| **Paper (Base)** | `#FDF6E3` | `--background` | `bg-background` | Fundo principal da página |
| **Paper Darker** | `#F5EED9` | `--color-paper-darker` | `bg-paper-darker` | Subseções, inputs em baixo relevo, cards secundários |
| **iOS Dark Text** | `#1C1C1E` | `--foreground` | `text-foreground` | Texto principal para contraste legível |
| **Muted Slate** | `#64748B` | `--muted-foreground` | `text-slate-500` | Textos secundários, legendas e placeholders |
| **Glass Base** | `rgba(253, 246, 227, 0.7)` | — | `.glass` | Camadas flutuantes e overlays translúcidos |

### B. Cores de Status Clínico (Semânticas)
Mapeadas para sinalizações de prontuários, agendamentos e transações financeiras:
- **Confirmado (Confirmed):** `#10B981` (`--color-status-confirmed` | `.status-confirmed`) - Agendamento ok, sucesso.
- **Pendente (Pending):** `#F59E0B` (`--color-status-pending` | `.status-pending`) - Aguardando ação, aviso.
- **Cancelado (Canceled):** `#F87171` (`--color-status-canceled` | `.status-canceled`) - Cancelamentos, erros.
- **Pago (Paid):** `#059669` (`--color-status-paid` | `.status-paid`) - Confirmação financeira positiva.
- **Falta (No-show):** `#94A3B8` (`--color-status-noshow` | `.status-noshow`) - Paciente faltoso.
- **Finalizado (Completed):** `#64748B` (`--color-status-completed` | `.status-completed`) - Sessão concluída.

---

## 📐 3. Espaçamento, Layout e Densidade Global

O layout do Ogni respira em um grid baseado em múltiplos de **8px (0.5rem)**, ajustando-se automaticamente a três predefinições globais de densidade.

### A. Escala de Densidade Global
A densidade controla o padding do card, o espaçamento de grid e o tamanho de controles:
```css
/* style.css: Global spacing configuration */
--density-spacing-compact: 0.19rem;
--density-spacing-comfortable: 0.24rem;
--density-spacing-spacious: 0.29rem;
```
1. **Compacto:** Reduz gaps e paddings em até 20% para exibições densas de dados (`p-4`, `gap-3`).
2. **Confortável (Padrão):** O balanço padrão do Ogni para leitura e relaxamento visual (`p-6` ou `p-8`, `gap-6`).
3. **Arejado (Spacious):** Espaçamento amplo com foco em ritmo e fluidez editorial (`p-8` a `p-12`, `gap-8`).

### B. Tamanho dos Controles (Control Heights)
Para garantir alinhamento perfeito de inputs e botões adjacentes:
- **Padrão Principal (h-12):** `h-12` (48px) - Altura oficial para inputs, botões normais e selects.
- **Compacto (h-10):** `h-10` (40px) - Altura para sub-botões ou ações secundárias.
- **Ações de Destaque (h-14):** `h-14` (56px) - Altura para botões primários de formulários ou inputs especiais.

---

## 📐 4. Geometria e Escala de Arredondamento (Border Radius)

Seguimos a diretriz de **Geometria Suave e Extrema** (friendly bento style). É proibido o uso de cantos discretos de frameworks antigos (como rounded-md/lg de 6-8px), exceto para badges em formato pílula.

| Classe Tailwind | Medida Real | Uso Recomendado |
| :--- | :--- | :--- |
| `rounded-xl` | `12px` (0.75rem) | **Limite Mínimo:** Botões e inputs normais |
| `rounded-2xl` | `16px` (1rem) | Sub-cards internos, painéis compactos |
| `rounded-3xl` | `24px` (1.5rem) | Cards principais pequenos e popovers |
| `rounded-[1.25rem]` | `20px` (1.25rem) | Cabeçalhos de cards e contêineres de ícones de status |
| `rounded-[2rem]` | `32px` (2rem) | **Bento Cards Padrão:** O estilo clássico do Ogni |
| `rounded-[2.5rem]` | `40px` (2.5rem) | Cards de destaque gigantes e layouts de seção externa |
| `rounded-full` | `9999px` | Avatars, Badges de Status e Pílulas de Seleção |

---

## ✨ 5. Profundidade Física (Neumorfismo e Glassmorfismo)

Toda elevação ou profundidade é simulada por iluminação física em vez de sombras pretas tradicionais. Use as classes utilitárias definidas no `style.css`:

### A. Utilitários Neumórficos
- `.neu-flat`: Extrusão suave de luz. Simula um botão ou card levemente elevado. Utiliza gradiente de `#FDF6E3` para `#F5EED9`.
- `.neu-pressed`: Efeito de baixo relevo. Perfeito para estados ativos (active/pressed) e inputs textuais.
- `.neu-convex`: Gradiente de destaque curvo tridimensional, usado para botões de conversão e CTAs premium.
- `.neu-card`: Sombra tridimensional dupla projetada (sombra escura sutil no canto inferior direito + brilho branco invertido no canto superior esquerdo).

### B. Camadas de Vidro (Glassmorphic)
- `.glass`: Aplica um desfoque de fundo de `12px` com saturação de `180%` e uma borda branca de `rgba(255, 255, 255, 0.3)`. Usado em Navbars fixas, painéis suspensos ou modais sobrepostos.

---

## 🖋️ 6. Tipografia e Escrita Editorial

- **Fonte Principal (Body):** "SF Pro Display" (padrão iOS) ou "Inter" (`--font-ios`).
- **Títulos (Headings):** Estética moderna editorial. Sempre use peso **Bold/Black** (`font-bold` ou `font-black`) com espaçamento de letras **apertado** (`tracking-tight` ou `tracking-tighter`).
- **Micro-labels (Tags & Subtítulos menores):** Letras pequenas com espaçamento **extremamente arejado** e em caixa alta:
  ```html
  <span class="text-[10px] font-black uppercase tracking-widest text-slate-500">
    Legenda Semântica
  </span>
  ```

---

## 📋 7. Diretrizes Visuais de Interface (Do's & Don'ts)

### ✅ Práticas Recomendadas (Do's)
- **Consistência de Cabeçalhos:** Todo card principal em um painel Bento deve ter o cabeçalho padronizado: contêiner de ícone `w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20` com ícone `w-6 h-6`.
- **Efeitos de Hover Dinâmicos:** Elementos clicáveis devem ter transição longa e suave (`transition-all duration-500 hover:scale-[1.02] hover:shadow-xl`).
- **Bordas finas translúcidas:** Use `border border-slate-200/20` para separar seções sem criar poluição visual.

### ❌ Práticas Proibidas (Don'ts - Purple Ban & Clichés)
- **Proibido Tons de Roxo (Purple Ban):** Nunca utilize roxo, violeta ou rosa como destaque visual. O design system baseia-se em tons quentes de papel, ardósia escuro e verde clínico.
- **Proibido Cores Hardcoded:** É estritamente proibido o uso de cores hexadecimais brutas nos atributos HTML/CSS. Sempre use variáveis ou classes utilitárias semânticas.
- **Proibido "Card-in-Card" Pesados:** Não crie cards com sombras empilhadas um dentro do outro. Em cards Bento principais, utilize contêineres de bordas finas com fundos levemente translúcidos (`bg-white/40 border border-slate-200/40`) para sub-elementos.

---

## 🔍 8. Auditor de Compliance do Design System

O Ogni conta com um sistema de auditoria integrada viva e dinâmica acessível pelo painel administrativo.

- **Acesso:** `/admin/design-system` (apenas perfis Owner/Psicólogo).
- **Scanner Automatizado (`designSystemScanner.ts`):** Varre dinamicamente a árvore do frontend em busca de desvios visuais como:
  - Cores hexadecimais cruas (hardcoded)
  - Arredondamento abaixo do padrão (`rounded-md` / `rounded-lg`)
  - Tamanhos de fonte customizados fora da escala padrão
  - Alturas de inputs fora do padrão `h-12`
- **Scores e Histórico:** O auditor gera um score geral de conformidade (meta de `>90%`) e armazena o progresso dos últimos 90 dias no `localStorage`.

---

## 🛠️ 9. Plano de Ação e Prioridades de Refatoração

As pendências identificadas pelo auditor estão estruturadas no plano abaixo para execução gradual:

### Prioridade 1: Padronização de Cabeçalhos e Ícones (Crítico)
*Alinhamento com o feedback do usuário sobre a inconsistência nas configurações.*
- **Status:** [x] COMPLETO (Configurações do WhatsApp reestruturadas e headers alinhados na tela `Settings.vue`).
- **O que foi feito:** O tamanho da aba Perfil, Atendimento, Aparência, IA e Contratos foram rigorosamente unificados. Aba Aparência reduzida a um único card, IA & Motor reduzido de `w-14` para o padrão `w-12`, Contratos envelopado com ícone sem sombras empilhadas.

### Prioridade 2: Substituição de Menus de Seleção Legados (Alto)
- **Status:** [x] COMPLETO.
- **O que foi feito:** Substituição de antigos dropdowns `<Select>` nativos de formulário por pílulas interativas de botão (`neu-flat` / `neu-pressed`) nas configurações do WhatsApp e mensagens.

### Prioridade 3: Correção das Cores Hardcoded em Widgets (Médio)
- **Status:** [ ] PENDENTE.
- **Próximo passo:** Migrar as 32 cores customizadas do componente `TimelineWidget.vue` e as cores de status do `PsychologistDashboard.vue` para utilizarem as novas classes utilitárias semânticas (`.status-*` e `--color-status-*`).

### Prioridade 4: Sincronização de Escala de Fonte Pequena (Baixo)
- **Status:** [ ] PENDENTE.
- **Próximo passo:** Varrer views substituindo tags `text-[10px]` sem tracking por `text-xs tracking-widest font-black uppercase`.
