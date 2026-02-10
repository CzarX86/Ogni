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

### Agenda, Políticas e Regras

- **PolicyTemplate**: Id, TenantId, Name, Type (Cancelamento, Reposição, Cobrança), Definition (Json/Serialized Class), IsActive.
- **AgendaSlot**: Id, TherapistId, StartTime, EndTime, State (Livre, Ocupado, Bloqueado, Flexibilização).
- **Appointment**: Id, SlotId, PatientId, Status (scheduled, confirmed, etc.), AppliedPolicyId.

### Clínica e IA (RorschAI)

- **AiSpecialization**: Id, Name (TCC, Jung, etc.), GuidelineUrl (Path para Markdown), Parameters (Json).
- **DiaryEntry/Habit**: Id, PatientId, Content, Type (Note, Habit, Event), SharedWithTherapist (Bool).
- **Tracker**: Id, PatientId, ContractId (opcional), Type (Checklist, Counter, Mood), Config (Json: "Beber X litros"), CurrentValue, History (Json).
- **AiPostDraft**: Id, AppointmentId, RawInput, ExpandedDraft, HumanBrainstormingNotes, Status (Draft, Approved, Persisted).

## 2. Dicionário de Estados (Enums)

- **AppointmentStatus**: `scheduled`, `pending_confirmation`, `confirmed`, `done`, `no_show`, `canceled_vacation`, `canceled_patient`, `canceled_therapist`.
- **PolicyType**: `cancellation`, `rescheduling`, `billing`, `vacation`.
- **TrackerType**: `habit_tracker`, `sentiment_tracker`, `event_tracker`.
