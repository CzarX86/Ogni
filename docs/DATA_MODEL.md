# Modelo de Dados — RorschApp

## 1. Entidades Principais

### Usuários e Acesso

- **Tenant/Clinica**: Id, Nome, Configs (ID do template de política).
- **Users**: Id, Email, PasswordHash, Role (Therapist, Patient, Accountant), TenantId.
- **Permissions**: RBAC por Role.

### Paciente e Tratamento

- **Patient**: Id, UserId, Nome, Email, WhatsApp, PrecoBase, Bio, DataOnboarding.
- **TherapeuticContract**: Id, PatientId, Version, Status (Draft, Pending, Signed, Expired), EffectiveFrom, SignedAt, HashDocumento, PdfUrl.
- **ContractClauseAcceptance**: Id, ContractId, ClauseId, AcceptedAt.
- **ContractSignatureEvidence**: Id, ContractId, IP, UserAgent, Fingerprint, Timestamp.
- **PatientVacation**: Id, PatientId, StartDate, EndDate, Status (Requested, Approved, Applied, Denied).

### Agenda e Consultas

- **AgendaSlot**: Id, TherapistId, StartTime, EndTime, State (Livre, Ocupado, Bloqueado, Flexibilização).
- **Appointment**: Id, SlotId, PatientId, Status (Agendada, Confirmada, Realizada, NoShow, Cancelada_Ferias, Cancelada_Paciente, Cancelada_Terapeuta), MotivoCancelamento.
- **AppointmentHistory**: Id, AppointmentId, Action (Criada, Confirmada, Cancelada, etc.), Timestamp, ActorId.

### Financeiro e Fiscal

- **FinancePlan**: Id, PatientId, Modality (Avulso, Pacote), ValorBase, DescontoTemporal (Valor, Validade).
- **Invoice**: Id, PatientId, Amount, Status (Pendente, Pago, Atrasado, Cancelado), DuplicatedInvoiceId (se houver ajuste/suspensão).
- **FiscalNote**: Id, InvoiceId, FileUrl, UploadedAt, UploadedBy (AccountantId).
- **AccountingReport**: Id, TenantId, Period, JsonData, Status.

### Clínica e IA

- **DiaryEntry/Habit**: Id, PatientId, Content, Type, CreatedAt.
- **Tracker**: Id, PatientId, Type (Checklist, Escala, Texto), Value, LastUpdated.
- **AiPreReport**: Id, PatientId, AppointmentId, Content (Audit trail do prompt usado), Status.
- **AiPostDraft**: Id, AppointmentId, Rawinput (Audio/Text), ExpandedDraft, TherapistApprovalStatus, FinalRecordId.

## 2. Dicionário de Estados (Enums)

- **AppointmentStatus**: `scheduled`, `pending_confirmation`, `confirmed`, `done`, `no_show`, `canceled_vacation`, `canceled_patient`, `canceled_therapist`.
- **ContractStatus**: `draft`, `sent`, `pending`, `signed`, `expired`, `rejected`, `suspended`.
- **VacationStatus**: `requested`, `applied`, `approved`, `denied`.
- **SlotState**: `free`, `busy`, `blocked`, `flexible`.
