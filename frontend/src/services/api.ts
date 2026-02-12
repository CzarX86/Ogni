import { getAuth, onAuthStateChanged } from "firebase/auth";
import { APP_STORAGE_KEYS, getSessionValue, migrateLocalToSession } from "./clientStorage";

const trimTrailingSlash = (value: string) => value.replace(/\/+$/, "");
const rawConfiguredApiUrl = String(import.meta.env.VITE_API_URL || "").trim();
const hasConfiguredApiUrl = rawConfiguredApiUrl.length > 0;
const BASE_URL = hasConfiguredApiUrl
    ? trimTrailingSlash(rawConfiguredApiUrl)
    : (import.meta.env.DEV ? "http://localhost:8000" : "");

const isSecurePage = typeof window !== "undefined" && window.location.protocol === "https:";
const isInsecureApiOnSecurePage = isSecurePage && BASE_URL.startsWith("http://");
if (import.meta.env.PROD && !hasConfiguredApiUrl) {
    console.error("[API] VITE_API_URL is missing in production. Configure an HTTPS backend URL during build.");
}
if (isInsecureApiOnSecurePage) {
    console.error("[API] Mixed-content blocked: frontend is HTTPS but VITE_API_URL is HTTP.");
}

const buildApiUrl = (endpoint: string) => {
    const normalizedEndpoint = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
    return BASE_URL ? `${BASE_URL}${normalizedEndpoint}` : normalizedEndpoint;
};

let authInitPromise: Promise<void> | null = null;

async function waitForAuthInitialization(timeoutMs = 2500): Promise<void> {
    const auth = getAuth();
    if (auth.currentUser) return;

    if (import.meta.env.DEV) {
        const stored = getSessionValue(APP_STORAGE_KEYS.devUser) || migrateLocalToSession(APP_STORAGE_KEYS.devUser);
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
        const stored = getSessionValue(APP_STORAGE_KEYS.devUser) || migrateLocalToSession(APP_STORAGE_KEYS.devUser);
        if (stored) {
            try {
                const devUser = JSON.parse(stored);
                if (devUser.isDev) token = 'local-dev-token';
            } catch (e) {
                console.error('Failed to parse dev user from session storage', e);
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
    const resolveErrorMessage = (payload: any): string => {
        if (!payload || typeof payload !== "object") return "";

        const detail = payload.detail;
        if (typeof detail === "string" && detail.trim()) return detail.trim();

        if (Array.isArray(detail) && detail.length > 0) {
            const first = detail[0];
            if (typeof first === "string" && first.trim()) return first.trim();
            if (first && typeof first === "object") {
                const fromMsg = String((first as any).msg || "").trim();
                if (fromMsg) return fromMsg;
                const loc = Array.isArray((first as any).loc) ? (first as any).loc.join(".") : "";
                if (loc && fromMsg) return `${loc}: ${fromMsg}`;
            }
        }

        if (detail && typeof detail === "object") {
            const fromMessage = String((detail as any).message || "").trim();
            if (fromMessage) return fromMessage;
        }

        const message = payload.message;
        if (typeof message === "string" && message.trim()) return message.trim();
        return "";
    };

    const message = resolveErrorMessage(data) || `${response.status} ${response.statusText}`;
    const error: any = new Error(message);
    error.response = { status: response.status, data };
    throw error;
}

async function parseApiResponse(response: Response) {
    const rawBody = await response.text();
    if (!rawBody || rawBody.trim().length === 0) {
        return null;
    }
    try {
        return JSON.parse(rawBody);
    } catch {
        const error: any = new Error("Invalid API response format. Check backend URL and Hosting routing.");
        error.response = {
            status: response.status,
            data: {
                detail: rawBody.slice(0, 220),
            },
        };
        throw error;
    }
}

export const api = {
    async get(endpoint: string, config?: { params?: Record<string, any> }) {
        const headers = await getHeaders();
        let url = buildApiUrl(endpoint);
        if (config?.params) {
            const searchParams = new URLSearchParams(config.params);
            url += (url.includes('?') ? '&' : '?') + searchParams.toString();
        }
        const response = await fetch(url, { headers });
        if (!response.ok) await throwApiError(response);
        return parseApiResponse(response);
    },

    async post(endpoint: string, data: any, config?: { signal?: AbortSignal }) {
        const headers = await getHeaders();
        const response = await fetch(buildApiUrl(endpoint), {
            method: "POST",
            headers,
            body: JSON.stringify(data),
            signal: config?.signal,
        });
        if (!response.ok) await throwApiError(response);
        return parseApiResponse(response);
    },

    async put(endpoint: string, data: any) {
        const headers = await getHeaders();
        const response = await fetch(buildApiUrl(endpoint), {
            method: "PUT",
            headers,
            body: JSON.stringify(data),
        });
        if (!response.ok) await throwApiError(response);
        return parseApiResponse(response);
    },

    async delete(endpoint: string) {
        const headers = await getHeaders();
        const response = await fetch(buildApiUrl(endpoint), {
            method: "DELETE",
            headers,
        });
        if (!response.ok) await throwApiError(response);
        return parseApiResponse(response);
    },
    async patch(endpoint: string, data: any, config?: { params?: Record<string, any> }) {
        const headers = await getHeaders();
        let url = buildApiUrl(endpoint);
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
        return parseApiResponse(response);
    },
};
