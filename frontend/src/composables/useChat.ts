import { ref, onUnmounted } from "vue";
import { whatsappService, type ChatMessage } from "@/services/whatsapp";

export function useChat(patientId: string) {
    const messages = ref<ChatMessage[]>([]);
    const isLoading = ref(false);
    const error = ref<string | null>(null);
    const unreadCount = ref(0);
    const hasMore = ref(true);
    const connectionLost = ref(false);
    let pollingInterval: ReturnType<typeof setInterval> | null = null;

    const fetchMessages = async (params?: { limit?: number; before?: string }) => {
        isLoading.value = true;
        error.value = null;
        try {
            const data = await whatsappService.getMessages(patientId, params);
            if (params?.before) {
                // Pagination: prepend older messages
                messages.value = [...data, ...messages.value];
            } else {
                messages.value = data;
            }
            if (data.length < (params?.limit || 50)) {
                hasMore.value = false;
            }
        } catch (e: any) {
            error.value = e.message || "Erro ao carregar mensagens";
        } finally {
            isLoading.value = false;
        }
    };

    const sendMessage = async (body: string) => {
        try {
            const result = await whatsappService.sendMessage(patientId, body);
            // Optimistic insert
            messages.value.push({
                id: result.message_id || crypto.randomUUID(),
                psychologist_id: "",
                patient_id: patientId,
                direction: "outbound",
                body,
                status: "sent",
                whatsapp_message_id: null,
                created_at: new Date().toISOString(),
            });
            return result;
        } catch (e: any) {
            throw e;
        }
    };

    const refreshUnreadCount = async () => {
        try {
            const data = await whatsappService.getUnreadCount();
            unreadCount.value = data.count;
        } catch {
            connectionLost.value = true;
        }
    };

    const startPolling = (intervalMs = 15000) => {
        stopPolling();
        pollingInterval = setInterval(() => {
            fetchMessages();
            refreshUnreadCount();
        }, intervalMs);
    };

    const stopPolling = () => {
        if (pollingInterval) {
            clearInterval(pollingInterval);
            pollingInterval = null;
        }
    };

    const loadOlder = async () => {
        if (!hasMore.value || messages.value.length === 0) return;
        const oldest = messages.value[0];
        if (!oldest) return;
        // Composite cursor: created_at for ordering + id for uniqueness (avoid duplicate/skip)
        await fetchMessages({ limit: 50, before: oldest.created_at, before_id: oldest.id });
    };

    // Auto-cleanup on unmount
    onUnmounted(() => stopPolling());

    return {
        messages,
        isLoading,
        error,
        unreadCount,
        hasMore,
        connectionLost,
        fetchMessages,
        sendMessage,
        refreshUnreadCount,
        startPolling,
        stopPolling,
        loadOlder,
    };
}
