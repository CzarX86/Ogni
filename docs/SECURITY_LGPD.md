# Segurança e LGPD — RorschApp

## 1. Tratamento de Dados Sensíveis

Dado que o sistema lida com dados de saúde (prontuários), a RorschApp adota uma postura de **Privacidade por Design (Privacy by Design)**.

### 1.1 Criptografia

- **Em Trânsito**: TLS 1.3 em todas as comunicações.
- **Em Repouso (Storage)**: Prontuários e áudios criptografados com chaves geradas por tenant (AES-256).
- **Banco de Dados**: Criptografia de colunas sensíveis (ex.: CPF, Email, Telefone).

### 1.2 Controle de Acesso (RBAC)

- **Terapeuta**: Acesso total aos seus pacientes e dados da clínica.
- **Paciente**: Acesso apenas aos seus próprios dados, agenda e financeiro.
- **Contador**: Acesso apenas a relatórios financeiros e área de upload de notas fiscais (bloqueio total a prontuários).

## 2. Conformidade LGPD

### 2.1 Princípios

- **Minimização**: Coletamos apenas o estritamente necessário para o serviço.
- **Finalidade**: Dados clínicos são usados apenas para suporte ao tratamento.
- **Transparência**: Políticas de privacidade claras exibidas no onboarding (Aceite por Cláusula).

### 2.2 Direitos do Titular

- O paciente pode solicitar exportação de seus dados (Portabilidade).
- O paciente pode solicitar exclusão, respeitando prazos legais de retenção de prontuários médicos/psicológicos (conforme normas do Conselho).

### 2.3 Retenção e Descarte

- Prontuários mantidos conforme regra do CRP (ex.: 5 anos após o último atendimento).
- Dados de usuários inativos são pseudoanonimizados ou deletados após o prazo legal.

## 3. Auditoria e Incidentes

- **Logs de Acesso**: Registro de quem acessou cada prontuário e quando.
- **Trilha de Auditoria**: Mudanças de contrato, registros de férias e assinaturas eletrônicas são persistidos com evidências técnicas (IP, Timestamp, Hash).
- **Notificação**: Plano de resposta a incidentes para notificar a ANPD e os titulares em caso de vazamento.

## 4. Camadas Adicionais de Segurança

- **Anonimização Contábil**: Exportações para o Portal do Contador devem obrigatoriamente anonimizar nomes de pacientes e detalhes clínicos, preservando apenas IDs internos, valores transacionais e datas fiscais.
- **Segurança da IA (Crisis Protocol)**: O Bot do Paciente possui "Guardrails" de segurança para detectar ideação suicida ou crises agudas. Nestes casos, o bot é programado para interromper o diálogo automático e direcionar obrigatoriamente para serviços de emergência e contato direto com o terapeuta.
- **Isolamento de Tenant**: Implementação de Row-Level Security (RLS) no banco de dados para garantir que dados de uma clínica nunca "vazem" para outra, mesmo em erros de aplicação.
