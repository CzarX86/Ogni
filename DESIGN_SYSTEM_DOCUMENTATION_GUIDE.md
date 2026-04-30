# Design System Documentation Guide

## 📚 Overview

A página do Design System foi transformada em uma **documentação viva e interativa** que serve como fonte única de verdade para toda a equipe.

## 🎯 Acesso

**URL:** `/admin/design-system`

## 📑 Estrutura da Página

### 1. **Overview** (Visão Geral)
- Scorecard de compliance em tempo real
- Comparação Original (2024) vs Atual (2026)
- Desvios detectados automaticamente
- Trend chart mostrando evolução

### 2. **Documentation** 📖 (NOVO!)
Documentação completa de todos os tokens do design system:

#### Colors
- **Warm Paper Palette** com swatches 120x120px
- Hex values, CSS variables, Tailwind classes
- Exemplos de uso (bg, text, border)
- **Semantic Status Colors:**
  - `--color-status-confirmed` (#10b981)
  - `--color-status-pending` (#f59e0b)
  - `--color-status-canceled` (#f87171)
  - `--color-status-paid` (#059669)
  - `--color-status-noshow` (#94a3b8)

#### Typography
- **Font Sizes:** text-xs → text-6xl (com exemplos visuais)
- **Font Weights:** thin, light, normal, medium, semibold, bold, extrabold, black
- **Tracking:** tighter, tight, normal, wide, wider, widest
- **Font Family Stack:** SF Pro Display, Inter, system-ui

#### Spacing
- **Padding Scale:** p-1 → p-12 (visual grid)
- **Gap Examples:** gap-1 → gap-12 com separadores visuais
- **Control Heights:** h-8, h-9, h-10, h-11, h-12, h-14, h-16

#### Border Radius
- **Values:** rounded-md (6px) → rounded-full
- **Visual Examples:** Cards com diferentes radius
- **Usage Guide:** Quando usar cada tamanho

#### Shadows & Depth
- **Shadow Levels:** sm, md, lg, xl, 2xl
- **Neumorphic Utilities:**
  - `.neu-flat` - Soft extrusion
  - `.neu-pressed` - Inset depth
  - `.neu-convex` - Gradient pop
  - `.neu-card` - Card shadow
  - `.neu-card-sm` - Small card shadow
- **Glassmorphism:** `.glass` class with backdrop blur

#### Animations
- **Entrance:** `animate-fade-in-up`
- **Hover Effects:** `hover:scale-[1.02]`, `hover-lift`
- **Loading:** `animate-pulse`, `animate-spin`
- **Durations:** 150ms, 200ms, 300ms, 500ms, 700ms

### 3. **Components** 🧩 (NOVO!)
Showcase interativo de componentes:

#### Buttons
- **Variants:** default, destructive, outline, secondary, ghost, link, neu
- **Sizes:** sm (h-8), default (h-9), lg (h-12), icon
- **States:** default, hover, active, disabled
- **Interactive:** Click para ver estados

#### Input Fields
- **States:** default, focus, disabled, error
- **Sizes:** h-12 (padrão)
- **Examples:** With icons, labels, placeholders

#### Cards
- **Types:**
  - Standard Card (rounded-[2rem])
  - Glass Card (backdrop-blur)
  - Neumorphic Card (.neu-card)
- **Examples:** Headers, content, footers

#### Badges
- **Variants:** default, secondary, outline, destructive
- **Colors:** All semantic colors
- **Sizes:** sm, default, lg

### 4. **Guidelines** 📋 (NOVO!)
Best practices e do's/don'ts:

#### Color Accessibility
- ✅ DO: Use design tokens
- ✅ DO: Maintain contrast ratios
- ❌ DON'T: Hardcode hex values
- ❌ DON'T: Use colors alone for meaning

#### Border Radius Usage
- **Cards:** rounded-[2rem] or rounded-[2.5rem]
- **Buttons:** rounded-xl minimum
- **Inputs:** rounded-2xl
- **Badges:** rounded-full

#### Animation Timing
| Duration | Usage |
|----------|-------|
| 150ms | Micro-interactions |
| 200ms | Small UI elements |
| 300ms | Standard transitions |
| 500ms | Layout changes |
| 700ms | Hero animations |

#### Spacing Principles
- **8px Grid System**
- **Consistent Gaps:** gap-6 or gap-8
- **Card Padding:** p-6 or p-8
- **Control Heights:** h-12 (48px) standard

### 5. **Fix Plan** 🔧
- Priority-ordered action items
- Specific code changes
- Estimated effort
- Trend tracking

### 6. **Colors** 🎨
- Análise de cores hardcoded
- Detecção de desvios
- Recomendações de tokens

## 🎯 Como Usar

### Para Desenvolvedores

1. **Antes de Codar:**
   - Acesse a aba **Documentation**
   - Busque o token necessário (search bar)
   - Copie a classe (click-to-copy)
   - Veja exemplos visuais

2. **Durante Desenvolvimento:**
   - Use a aba **Components** como referência
   - Teste variações interativamente
   - Siga as **Guidelines** para consistência

3. **Code Review:**
   - Verifique se classes seguem o design system
   - Use o scorecard para medir compliance
   - Reporte desvios encontrados

### Para Designers

1. **Criando Novos Designs:**
   - Consulte **Documentation** para tokens
   - Use **Components** como biblioteca
   - Siga **Guidelines** para consistência

2. **Revisando UI:**
   - Verifique **Fix Plan** para issues conhecidas
   - Monitore **Overview** para compliance
   - Identifique padrões problemáticos

### Para QA

1. **Testando UI:**
   - Use **Components** como referência visual
   - Verifique estados (hover, focus, disabled)
   - Teste animações e transições

2. **Reportando Bugs:**
   - Documente desvios do design system
   - Use screenshots da documentação
   - Referencie tokens específicos

## 🔍 Funcionalidades Interativas

### Search Bar
```
Digite para buscar tokens:
- "rounded-xl" → Mostra border radius examples
- "text-sm" → Mostra typography section
- "neu-card" → Mostra shadow utilities
```

### Click-to-Copy
```
1. Clique em qualquer classe/token
2. Copiado automaticamente
3. Feedback visual (checkmark verde)
4. Toast notification (em breve)
```

### Interactive Examples
```
- Hover sobre buttons para ver estados
- Click em inputs para ver focus
- Scroll para ver animações
- Toggle entre variants
```

## 📊 Exemplos de Uso

### Exemplo 1: Criando um Button
```vue
<!-- Documentation → Components → Buttons -->
<template>
  <!-- Primary Button -->
  <Button variant="default" size="lg">
    Click Me
  </Button>
  
  <!-- Neumorphic Button -->
  <Button variant="neu" size="default">
    Neumorphic
  </Button>
  
  <!-- Outline Button -->
  <Button variant="outline" size="sm">
    Cancel
  </Button>
</template>
```

### Exemplo 2: Usando Cores
```vue
<!-- Documentation → Colors -->
<template>
  <!-- Semantic Status Colors -->
  <div class="status-confirmed p-4 rounded-xl">
    Confirmed!
  </div>
  
  <!-- Warm Paper Background -->
  <div class="bg-paper p-6 rounded-[2rem]">
    Content
  </div>
</template>
```

### Exemplo 3: Typography
```vue
<!-- Documentation → Typography -->
<template>
  <!-- Header -->
  <h1 class="text-3xl font-black tracking-tight">
    Title
  </h1>
  
  <!-- Micro-label -->
  <span class="text-[10px] font-black uppercase tracking-widest">
    Label
  </span>
  
  <!-- Body Text -->
  <p class="text-base font-medium text-slate-700">
    Content
  </p>
</template>
```

### Exemplo 4: Spacing & Layout
```vue
<!-- Documentation → Spacing -->
<template>
  <!-- Card with proper spacing -->
  <Card class="p-8 gap-6">
    <CardHeader class="gap-4">
      <CardTitle class="text-2xl">Title</CardTitle>
    </CardHeader>
    <CardContent class="gap-4">
      <p class="text-base">Content</p>
    </CardContent>
  </Card>
</template>
```

### Exemplo 5: Shadows & Depth
```vue
<!-- Documentation → Shadows -->
<template>
  <!-- Neumorphic Card -->
  <div class="neu-card p-6">
    Content
  </div>
  
  <!-- Glass Effect -->
  <div class="glass p-6 rounded-2xl">
    Floating Content
  </div>
  
  <!-- Standard Shadow -->
  <div class="shadow-xl p-6 rounded-[2rem]">
    Elevated Content
  </div>
</template>
```

## 🎨 Quick Reference

### Color Tokens
```css
/* Warm Paper Palette */
--color-paper: #FDF6E3
--color-paper-darker: #F5EED9
--color-ios-text: #1C1C1E
--color-muted: #64748B

/* Status Colors */
--color-status-confirmed: #10b981
--color-status-pending: #f59e0b
--color-status-canceled: #f87171
--color-status-paid: #059669
--color-status-noshow: #94a3b8
```

### Typography Scale
```
text-xs    (12px)  - Micro labels
text-sm    (14px)  - Secondary text
text-base  (16px)  - Body text
text-lg    (18px)  - Emphasized
text-xl    (20px)  - Section titles
text-2xl   (24px)  - Card titles
text-3xl   (30px)  - Page titles
text-4xl   (36px)  - Display
text-5xl   (48px)  - Hero
text-6xl   (60px)  - Large hero
```

### Border Radius
```
rounded-md    (6px)   - ❌ Avoid (too small)
rounded-lg    (8px)   - ⚠️ Use sparingly
rounded-xl    (12px)  - ✅ Buttons, inputs minimum
rounded-2xl   (16px)  - ✅ Standard cards
rounded-[2rem] (32px) - ✅ Bento cards
rounded-[2.5rem] (40px) - ✅ Large cards
rounded-full  (9999px) - ✅ Circular, badges
```

### Shadow Levels
```
shadow-sm  - Subtle depth
shadow-md  - Medium elevation
shadow-lg  - Elevated elements
shadow-xl  - High elevation
shadow-2xl - Maximum elevation
```

### Animation Durations
```
duration-150 (150ms) - Micro-interactions
duration-200 (200ms) - Small elements
duration-300 (300ms) - Standard
duration-500 (500ms) - Layout changes
duration-700 (700ms) - Hero animations
```

## 📈 Mantendo a Documentação

### Adicionando Novos Tokens
1. Atualize `style.css` com novas variáveis
2. Adicione exemplos na aba **Documentation**
3. Atualize **Guidelines** se necessário
4. Rode scan para verificar compliance

### Atualizando Componentes
1. Modifique o componente base
2. Atualize showcase na aba **Components**
3. Teste todos os estados/variants
4. Documente breaking changes

### Reportando Issues
1. Use a aba **Fix Plan** para tracking
2. Documente o problema com screenshots
3. Sugira solução baseada nas guidelines
4. Atualize scorecard após fix

## 🎯 Próximos Passos

### Em Breve (v2.0)
- [ ] Dark mode documentation
- [ ] Motion preferences guide
- [ ] Accessibility checker
- [ ] Figma integration
- [ ] Auto-generated code snippets
- [ ] Performance guidelines
- [ ] Icon library showcase
- [ ] Data visualization patterns

### Contribuindo
1. **Encontrou um bug?** → Atualize Fix Plan
2. **Novo padrão?** → Adicione em Documentation
3. **Melhoria?** → Sugira em Guidelines
4. **Exemplo?** → Adicione em Components

---

**Última Atualização:** February 22, 2026  
**Versão:** 2.0  
**Mantido por:** Design System Team
