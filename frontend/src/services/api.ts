import { supabase } from './supabase'

function resolveApiBaseUrl(): string {
  // In development, always resolve dynamically from the current page hostname
  // so the app works when accessed from other devices on the local network.
  // VITE_API_URL in .env is ignored in dev — it only takes effect in production builds.
  if (import.meta.env.DEV && typeof window !== 'undefined') {
    const hostname = window.location.hostname;
    return `${window.location.protocol}//${hostname}:8000`;
  }
  const configured = String(import.meta.env.VITE_API_URL || "").trim();
  if (configured) return configured.replace(/\/+$/, "");
  return "";
}

const BASE_URL = resolveApiBaseUrl();

const isSecurePage = typeof window !== "undefined" && window.location.protocol === "https:";
const isInsecureApiOnSecurePage = isSecurePage && BASE_URL.startsWith("http://");
if (import.meta.env.PROD && !BASE_URL) {
    console.error("[API] VITE_API_URL is missing in production. Configure an HTTPS backend URL during build.");
}
if (isInsecureApiOnSecurePage) {
    console.error("[API] Mixed-content blocked: frontend is HTTPS but VITE_API_URL is HTTP.");
}

const buildApiUrl = (endpoint: string) => {
    let cleanEndpoint = endpoint.trim();
    if (cleanEndpoint.length > 1 && cleanEndpoint.endsWith("/")) {
        cleanEndpoint = cleanEndpoint.slice(0, -1);
    }
    const normalizedEndpoint = cleanEndpoint.startsWith("/") ? cleanEndpoint : `/${cleanEndpoint}`;
    return BASE_URL ? `${BASE_URL}${normalizedEndpoint}` : normalizedEndpoint;
};

async function getHeaders() {
    const headers: Record<string, string> = {
        "Content-Type": "application/json",
    }

    try {
        const { data: { session } } = await supabase.auth.getSession()
        if (session?.access_token) {
            headers["Authorization"] = `Bearer ${session.access_token}`
        }
    } catch {
        // Return headers without Authorization; the server will reject with 401
    }

    return headers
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
