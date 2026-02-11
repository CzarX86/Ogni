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

export const whatsappService = {
    async getStatus(): Promise<WhatsappStatus> {
        return api.get("/whatsapp/status");
    },
    async connect(): Promise<ConnectResponse> {
        return api.post("/whatsapp/connect", {});
    },
    async disconnect(): Promise<any> {
        return api.post("/whatsapp/disconnect", {});
    }
};
