# UI Design System: "Soft Modern"

This document serves as the official design guide for the RorschApp application. All future UI development should adhere to these principles to maintain a premium, welcoming, and cohesive user experience.

---

## 🎨 Core Palette: "Warm Paper"

The palette is designed to be "psychology-friendly"—warm, inviting, and easy on the eyes.

| Token          | Value                      | Tailwind Class    | Usage                                        |
| :------------- | :------------------------- | :---------------- | :------------------------------------------- |
| **Paper**      | `#FDF6E3`                  | `bg-paper`        | Primary Page Background (Solarized-inspired) |
| **Paper Dark** | `#F5EED9`                  | `bg-paper-darker` | Subtle section backgrounds or depth layers   |
| **iOS Text**   | `#1C1C1E`                  | `text-slate-900`  | Primary text for maximum readability         |
| **Muted**      | `#64748B`                  | `text-slate-500`  | Secondary info, labels, and placeholders     |
| **Glass**      | `rgba(253, 246, 227, 0.7)` | `.glass`          | Standard Glassmorphic background (with blur) |

---

## 📐 Layout & Geometry

### 1. The Bento Grid Pattern

Organize information into distinct, card-like blocks with high visual separation.

- **Border Radius**: Use `--radius: 1.25rem` (20px) as the default for components. For large Bento cards, use `rounded-[2rem]` or `rounded-[2.5rem]`.
- **Padding**: Standard bento card padding is `p-6` or `p-8`.
- **Gap**: Consistently use `gap-6` or `gap-8` for grid layouts.

### 2. Glassmorphism

Apply the `.glass` utility to floating or overlay elements.

- **Blur**: `backdrop-filter: blur(12px) saturate(180%)`
- **Border**: `1px solid rgba(255, 255, 255, 0.3)`
- **Targets**: Navbar, Chat Sheet, Dialogs, Floating Action Buttons.

### 3. UI Density (Global Breathing)

The system now supports three global spacing presets. The app default is **Confortável** (medium breathing).

- **Compacto**: Higher information density, less whitespace.
- **Confortável** (default): Balanced breathing and readability.
- **Arejado**: More whitespace and softer pacing.

Technical note:
- Density is controlled globally through the Tailwind spacing scale (`--spacing`) and applied from user preferences (`settings.ui.density`).
- Because this is global, spacing, gaps, margins, paddings, and control heights adjust together across the app.

---

## ✨ Interaction & Effects

### 1. Neumorphism (Refined)

Always use the recalibrated utilities for physical depth. These are defined in `style.css`:

- `.neu-flat`: Soft extrusion (default for buttons and secondary cards).
- `.neu-pressed`: Inset depth (active states or form inputs).
- `.neu-convex`: Gradient-based "pop" for premium call-to-actions.

### 2. Motion Principles

Every new view or card should feel "alive":

- **Entrance**: Use `animate-fade-in-up` with staggered delays (`delay-75`, `delay-150`).
- **Hovers**: Add `hover:scale-[1.02] hover:shadow-xl transition-all duration-500`.
- **Smoothness**: Always use `duration-700` or `duration-500` for layout transitions.

---

## 🖋️ Typography

- **Body & Controls**: "SF Pro Display" (iOS default) or "Inter".
- **Headers**: Use **Bold/Black** weight with **tight tracking** (`tracking-tight`) to create a "modern editorial" look.
- **Micro-labels**: For tags and category descriptors, use:
  ```html
  <span class="text-[10px] font-black uppercase tracking-widest text-slate-400"
    >Label</span
  >
  ```

---

## 🛠️ Implementation Checklist

- [ ] Is the background set to `var(--color-paper)`?
- [ ] Does the container have `rounded-[2rem]` or higher?
- [ ] Is there an entrance animation (`animate-fade-in-up`)?
- [ ] Are shadows soft yet visible?
- [ ] Does the element "breathe" (generous whitespace/padding)?
