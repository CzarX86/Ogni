# Antigravity Rules: "Soft Modern" Design System

When building or modifying UI components in this project, **always** adhere to the "Soft Modern" aesthetic documented in [DESIGN_SYSTEM.md](file:///Users/juliocezar/Dev/personal/PsicoSecretary$/DESIGN_SYSTEM.md).

## 🚀 AI Constraints & Priorities

1. **Backgrounds**: Never use `#FFFFFF` or `bg-white` for page backgrounds. Always use `var(--color-paper)` (#FDF6E3).
2. **Cards**: Prefer `rounded-[2rem]` or higher. Apply `.glass` for floating elements.
3. **Typography**: Titles must be `font-bold tracking-tight`. Labels must be micro-caps: `text-[10px] font-black uppercase tracking-widest`.
4. **Depth**: Use `.neu-flat`, `.neu-pressed`, or `.neu-convex` instead of generic Tailwind shadows for primary components.
5. **Animation**: Every new view or major component **must** include `animate-fade-in-up`. Use staggered delays for children.
6. **Interaction**: Always add `hover:scale-[1.02] transition-all` to clickable cards.

## 🎨 Token Reference

- **Warm Canvas**: `#FDF6E3`
- **Text**: `#1C1C1E` (Slate 900)
- **Glass**: Backdrop-blur 12px, 70% opacity.

_Reference the root [DESIGN_SYSTEM.md](file:///Users/juliocezar/Dev/personal/PsicoSecretary$/DESIGN_SYSTEM.md) for full layout and geometry specifications._
