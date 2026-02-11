export interface DocSection {
  id: string;
  title: string;
  category: string;
}

export const docRegistry: DocSection[] = [
  { id: 'overview', title: 'Visão Geral', category: 'Início' },
  { id: 'agenda', title: 'Agenda e Consultas', category: 'Funcionalidades' },
  { id: 'patients', title: 'Gestão de Pacientes', category: 'Funcionalidades' },
  { id: 'finance', title: 'Financeiro', category: 'Funcionalidades' },
  { id: 'records', title: 'Prontuário e Evoluções', category: 'Funcionalidades' },
  { id: 'whatsapp', title: 'Integração WhatsApp', category: 'Funcionalidades' },
  { id: 'ai-secretary', title: 'Secretária IA (Agno)', category: 'Inteligência Artificial' },
];
