# Arquitetura do Sistema — RorschApp

## 1. Visão de Alto Nível

A plataforma RorschApp é um ecossistema SaaS multi-tenant focado na gestão terapêutica. A arquitetura é baseada em micro-serviços (ou módulos bem delimitados) para garantir escalabilidade e manutenção.

### 1.1 Componentes Principais

1.  **Backend (API)**:
    - Motor principal que gerencia domínios: Agenda, Financeiro, Fiscal, Clínica, Chat.
    - Implementa RBAC (Role-Based Access Control) por papel (Terapeuta, Paciente, Contador).
    - Gerencia isolamento de dados por Tenant ID.

2.  **Web App Terapeuta/Backoffice**:
    - Interface centralizada para gestão total da clínica.
    - Painel financeiro, relatórios, gestão de contratos e agenda.

3.  **PWA Paciente**:
    - Aplicativo leve (Progressive Web App) focado em experiência mobile.
    - Fluxos de agendamento, diário, pagamentos e download de notas.

4.  **Portal do Contador**:
    - Visão restrita para exportação de relatórios financeiros e upload de NFs.

5.  **Motor de Políticas (v1)**:
    - Componente central que processa as regras de negócio parametrizáveis (confirmação, cancelamento, reposição, férias).

6.  **Módulo de Inteligência Artificial**:
    - Integração com LLMs para processamento de áudios (pós-consulta), geração de relatórios (pré-consulta) e triagem de chat.

### 1.2 Diagrama de Fluxo (Simplificado)

```mermaid
graph TD
    A[PWA Paciente] --> B[API Backend]
    C[Web Terapeuta] --> B
    D[Portal Contador] --> B
    B --> E[(Banco de Dados)]
    B --> F[Motor de Políticas]
    B --> G[Módulo IA]
    B --> H[Storage - NFs/Prontuários]
```

## 2. Fronteiras e Responsabilidades

- **Segurança**: Autenticação via JWT/OAuth, criptografia de prontuários (AES-256).
- **Comunicação**: Mensageria/Notificações (Email/WhatsApp/Webhook) com sistema de retry.
- **Observabilidade**: Logs estruturados em todos os níveis.
