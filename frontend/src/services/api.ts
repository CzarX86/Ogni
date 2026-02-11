import { getAuth, onAuthStateChanged } from "firebase/auth";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

let authInitPromise: Promise<void> | null = null;

async function waitForAuthInitialization(timeoutMs = 2500): Promise<void> {
    const auth = getAuth();
    if (auth.currentUser) return;

    if (import.meta.env.DEV) {
        const stored = localStorage.getItem('psico_dev_user');
        if (stored) return;
    }

    if (!authInitPromise) {
        authInitPromise = new Promise((resolve) => {
            let settled = false;
            const finish = () => {
                if (settled) return;
                settled = true;
                resolve();
            };

            const timer = window.setTimeout(() => {
                unsubscribe();
                finish();
            }, timeoutMs);

            const unsubscribe = onAuthStateChanged(auth, () => {
                window.clearTimeout(timer);
                unsubscribe();
                finish();
            });
        });
    }

    await authInitPromise;
}

async function getHeaders() {
    const auth = getAuth();
    await waitForAuthInitialization();

    let token: string | null = null;
    
    const user = auth.currentUser;
    if (user) {
        token = await user.getIdToken();
    } else if (import.meta.env.DEV) {
        // Fallback for mock auth in dev mode
        const stored = localStorage.getItem('psico_dev_user');
        if (stored) {
            try {
                const devUser = JSON.parse(stored);
                if (devUser.isDev) token = 'local-dev-token';
            } catch (e) {
                console.error('Failed to parse dev user from localStorage', e);
            }
        }
    }

    const headers: Record<string, string> = {
        "Content-Type": "application/json",
    };

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    return headers;
}

async function throwApiError(response: Response): Promise<never> {
    let data: any = null;
    try {
        data = await response.json();
    } catch {
        data = { detail: response.statusText };
    }
    if (Array.isArray(data?.detail)) {
        data.detail = data.detail[0]?.msg || data.detail;
    }
    const message = data?.detail || data?.message || `${response.status} ${response.statusText}`;
    const error: any = new Error(message);
    error.response = { status: response.status, data };
    throw error;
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
        if (!response.ok) await throwApiError(response);
        return response.json();
    },

    async post(endpoint: string, data: any) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "POST",
            headers,
            body: JSON.stringify(data),
        });
        if (!response.ok) await throwApiError(response);
        return response.json();
    },

    async put(endpoint: string, data: any) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "PUT",
            headers,
            body: JSON.stringify(data),
        });
        if (!response.ok) await throwApiError(response);
        return response.json();
    },

    async delete(endpoint: string) {
        const headers = await getHeaders();
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            method: "DELETE",
            headers,
        });
        if (!response.ok) await throwApiError(response);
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
        if (!response.ok) await throwApiError(response);
        return response.json();
    },
};
