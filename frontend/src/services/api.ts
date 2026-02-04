import { getAuth } from "firebase/auth";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function getHeaders() {
    const auth = getAuth();
    const user = auth.currentUser;
    const headers: Record<string, string> = {
        "Content-Type": "application/json",
    };

    if (user) {
        const token = await user.getIdToken();
        headers["Authorization"] = `Bearer ${token}`;
    }

    return headers;
}

export const api = {
    async get(endpoint: string, config?: { params?: Record<string, any> }) {
        const headers = await getHeaders();
        let url = `${BASE_URL}${endpoint}`;
        if (config?.params) {
            const searchParams = new URLSearchParams(config.params);
            url += (url.includes('?') ? '&' : '?') + searchParams.toString();
        }
        const response = await fetch(url, { headers });
        if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
        return response.json();
    },

    async post(endpoint: string, data: any) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "POST",
            headers,
            body: JSON.stringify(data),
        });
        if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
        return response.json();
    },

    async put(endpoint: string, data: any) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "PUT",
            headers,
            body: JSON.stringify(data),
        });
        if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
        return response.json();
    },

    async delete(endpoint: string) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "DELETE",
            headers,
        });
        if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
        return response.json();
    },
    async patch(endpoint: string, data: any, config?: { params?: Record<string, any> }) {
        const headers = await getHeaders();
        let url = `${BASE_URL}${endpoint}`;
        if (config?.params) {
            const searchParams = new URLSearchParams(config.params);
            url += (url.includes('?') ? '&' : '?') + searchParams.toString();
        }
        const response = await fetch(url, {
            method: "PATCH",
            headers,
            body: data ? JSON.stringify(data) : undefined,
        });
        if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
        return response.json();
    },
};
