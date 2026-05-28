import { ref, nextTick } from "vue";
import { whatsappService, type NotificationSettings } from "@/services/whatsapp";

export function useWhatsAppSettings() {
    const settings = ref<NotificationSettings>({
        confirmations_enabled: true,
        reminders_24h_enabled: true,
        reminders_1h_enabled: false,
        trigger_moment: "ambos",
    });
    const isLoading = ref(false);
    const error = ref<string | null>(null);
    const isSaving = ref(false);

    const fetchSettings = async () => {
        isLoading.value = true;
        error.value = null;
        try {
            const data = await whatsappService.getNotificationSettings();
            settings.value = data;
        } catch (e: any) {
            error.value = e.message || "Erro ao carregar configuracoes";
        } finally {
            isLoading.value = false;
        }
    };

    const saveSettings = async () => {
        isSaving.value = true;
        error.value = null;
        try {
            const data = await whatsappService.saveNotificationSettings(settings.value);
            settings.value = data;
        } catch (e: any) {
            error.value = e.message || "Erro ao salvar configuracoes";
            throw e;
        } finally {
            isSaving.value = false;
        }
    };

    const updateSetting = async <K extends keyof NotificationSettings>(
        key: K,
        value: NotificationSettings[K],
    ) => {
        settings.value[key] = value;
        // Auto-save with nextTick to batch rapid changes
        await nextTick();
        await saveSettings();
    };

    return {
        settings,
        isLoading,
        error,
        isSaving,
        fetchSettings,
        saveSettings,
        updateSetting,
    };
}
