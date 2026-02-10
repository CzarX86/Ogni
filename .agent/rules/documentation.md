---
trigger: always_on
---

# Documentation Standard (Antigravity Role)

This rule ensures that the system documentation is a living, high-quality asset, synchronized with every feature deployment.

## Triggers

Documentation MUST be created or updated when:

- A new **Tool** is added to the AI Agent (e.g., in `backend/app/agents/tools/`).
- A new **Frontend View** or major component is implemented.
- The **Data Schema** (Pydantic models) is significantly changed.
- New **Integrations** or environment configurations are introduced.

## Execution Requirements

1. **Markdown Enrichment**:
   - Use GitHub-style **Alerts** (`> [!TIP]`, `> [!IMPORTANT]`) to highlight best practices.
   - Use **Tables** for mapping statuses, roles, or configurations.
   - Maintain a clear hierarchy with H1, H2, and H3.
2. **Professional Language (PT-BR)**:
   - Use a tone that is professional, empathetic, and clinical-focused.
   - Avoid technical jargon unless necessary, or explain it in the context of the user's benefit.
3. ** Registry Integrity**:
   - Always add/update entries in `frontend/src/docs/docs-config.ts`.
4. **AI-First Documentation**:
   - Every feature page must explicitly mention how the **Secretária IA** interacts with that specific feature.
5. **Verification**:
   - The agent must verify that the new `.md` file exists and is correctly registered before completing the task.

## Page Structure Template

- **H1 Header**: Nome da funcionalidade.
- **Intro**: O que é e qual problema resolve.
- **Recursos**: Detalhamento técnico/funcional.
- **Como Usar**: Passo a passo simples.
- **Integração com IA**: Comandos exemplares.
- **Dicas**: Notas de boas práticas.

_Strict adherence to this rule is mandatory for all future tasks._
