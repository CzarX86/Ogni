import { api } from "./api";

export interface WhatsappStatus {
    instance: {
        instanceName: string;
        state: string;
    };
}

export interface ConnectResponse {
    status?: string;
    message?: string;
    base64?: string;
    code?: string;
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
