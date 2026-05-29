import { api } from "./api";

export interface WhatsappStatus {
    instance: {
        instanceName: string;
        state: string;
    };
    exists?: boolean;
}

export interface ConnectResponse {
    status?: string;
    message?: string;
    base64?: string;
    code?: string;
    pairingCode?: string;
    raw?: unknown;
}

// Chat
export interface ChatMessage {
    id: string;
    psychologist_id: string;
    patient_id: string;
    direction: "inbound" | "outbound";
    body: string;
    status: string;
    whatsapp_message_id: string | null;
    created_at: string;
}

// Templates
export interface Template {
    id: string;
    psychologist_id: string;
    event_type: string;
    body: string;
    is_active: boolean;
    provider_template_id: string | null;
    created_at: string;
    updated_at: string;
}

// Settings
export interface NotificationSettings {
    confirmations_enabled: boolean;
    reminders_24h_enabled: boolean;
    reminders_1h_enabled: boolean;
    trigger_moment: "agendamento" | "confirmacao" | "ambos";
}

export const whatsappService = {
    async getStatus(): Promise<WhatsappStatus> {
        return api.get("/whatsapp/status");
    },
    async connect(): Promise<ConnectResponse> {
        return api.post("/whatsapp/connect", {});
    },
    async disconnect(): Promise<any> {
        return api.post("/whatsapp/disconnect", {});
    },

    // ── Chat ──────────────────────────────────────────────
    async getMessages(
        patientId: string,
        params?: { limit?: number; before?: string; before_id?: string },
    ): Promise<ChatMessage[]> {
        return api.get(`/whatsapp/chat/${patientId}`, params ? { params } : undefined);
    },

    async sendMessage(
        patientId: string,
        body: string,
    ): Promise<{ ok: boolean; message_id: string; status: string }> {
        return api.post("/whatsapp/chat/send", { patient_id: patientId, body });
    },

    async getUnreadCount(): Promise<{ count: number }> {
        return api.get("/whatsapp/chat/unread");
    },

    // ── Templates ─────────────────────────────────────────
    async getTemplates(eventType?: string): Promise<Template[]> {
        return api.get(
            "/whatsapp/templates",
            eventType ? { params: { event_type: eventType } } : undefined,
        );
    },

    async createTemplate(data: {
        event_type: string;
        body: string;
        is_active?: boolean;
    }): Promise<Template> {
        return api.post("/whatsapp/templates", data);
    },

    async updateTemplate(
        id: string,
        data: { event_type?: string; body?: string; is_active?: boolean },
    ): Promise<Template> {
        return api.put(`/whatsapp/templates/${id}`, data);
    },

    async deleteTemplate(id: string): Promise<void> {
        return api.delete(`/whatsapp/templates/${id}`);
    },

    // ── Settings ──────────────────────────────────────────
    async getNotificationSettings(): Promise<NotificationSettings> {
        return api.get("/whatsapp/settings");
    },

    async saveNotificationSettings(
        data: Partial<NotificationSettings>,
    ): Promise<NotificationSettings> {
        return api.put("/whatsapp/settings", data);
    },
};
