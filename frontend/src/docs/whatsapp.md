# Integração com WhatsApp

O RorschApp utiliza o WhatsApp como canal principal de comunicação e autenticação, garantindo que o psicólogo e seus pacientes estejam sempre conectados de forma fluida e segura.

## Autenticação via WhatsApp (Login)

Substituímos o tradicional e-mail/senha por um fluxo de acesso baseado em códigos OTP (One-Time Password) enviados diretamente para o WhatsApp do profissional.

### Como Funciona

1. O usuário insere seu número de telefone (com DDD).
2. O sistema verifica o registro no banco de dados.
3. Um código de 6 dígitos é enviado via WhatsApp.
4. Ao inserir o código correto, o acesso à plataforma é liberado.

> [!IMPORTANT]
> **Segurança**: Os códigos possuem validade de 10 minutos e existe um limite de 5 tentativas de erro. Após isso, o código é invalidado. Há também um limite de 5 solicitações por hora para evitar abusos.

---

## Evolution API

Utilizamos a **Evolution API** como nossa ponte de comunicação oficial com o WhatsApp. Para manter robustez com `WHATSAPP-BAILEYS`, o sistema opera com confirmação de entrega (ACK), retentativas automáticas e fallback para texto quando interativos não forem suportados.

### Recursos Integrados

- **Envio de Mensagens**: Textos automáticos com rastreio de ACK (entrega/leitura).
- **Fila de Reenvio (Outbox)**: Falhas temporárias entram em retentativa automática sem perder mensagens.
- **Fallback de Interação**: Se botão/lista falhar, o fluxo segue por menu numérico em texto.
- **Sincronização de Foto**: A IA pode buscar a foto de perfil do seu paciente para facilitar a identificação visual na clínica.
- **Status em Tempo Real**: O sistema monitora se a sua instância está conectada.

---

## Automação e Lembretes

A integração com o WhatsApp permite que você configure lembretes automáticos para seus pacientes:

- **Lembretes de 24h/1h**: Envio automático antes de cada sessão.
- **Link de Sessão**: Envio do link da sala virtual 5 minutos antes para consultas online.
- **Cobrança Pré-pago**: Notificações para pacientes com modalidade de pagamento antecipado.

---

## Integração com IA (Secretária)

A Secretária IA utiliza o WhatsApp para ser proativa em seu favor:

| Funcionalidade           | Descrição                                                                                   |
| :----------------------- | :------------------------------------------------------------------------------------------ |
| **Confirmação Proativa** | A IA nota um horário vago e sugere enviar uma mensagem para um paciente na lista de espera. |
| **Envio de Relatórios**  | Você pode pedir à IA: "Envie meu relatório de evolução da Ana para o WhatsApp dela em PDF." |
| **Gestão de Crises**     | Alertas via WhatsApp quando a IA detecta padrões de risco em anotações clínicas recentes.   |

---

> [!TIP]
> **Dica de Estabilidade**: Mantenha seu celular conectado à internet e a bateria carregada para garantir que as mensagens automatizadas sejam entregues sem interrupções. O sistema monitora ACK e faz retentativas automáticas quando houver falha temporária.
