import { ref, computed } from "vue";
import { whatsappService, type Template } from "@/services/whatsapp";

export function useTemplates() {
    const templates = ref<Template[]>([]);
    const isLoading = ref(false);
    const error = ref<string | null>(null);

    const fetchTemplates = async (eventType?: string) => {
        isLoading.value = true;
        error.value = null;
        try {
            const data = await whatsappService.getTemplates(eventType);
            templates.value = data;
        } catch (e: any) {
            error.value = e.message || "Erro ao carregar templates";
        } finally {
            isLoading.value = false;
        }
    };

    const saveTemplate = async (
        data: {
            id?: string;
            event_type: string;
            body: string;
            is_active?: boolean;
        },
    ): Promise<Template> => {
        try {
            if (data.id) {
                const { id, ...updateData } = data;
                const updated = await whatsappService.updateTemplate(id, updateData);
                const idx = templates.value.findIndex((t) => t.id === id);
                if (idx !== -1) {
                    templates.value[idx] = updated;
                }
                return updated;
            } else {
                const created = await whatsappService.createTemplate(data);
                templates.value.push(created);
                return created;
            }
        } catch (e: any) {
            error.value = e.message || "Erro ao salvar template";
            throw e;
        }
    };

    const deleteTemplate = async (id: string) => {
        try {
            await whatsappService.deleteTemplate(id);
            templates.value = templates.value.filter((t) => t.id !== id);
        } catch (e: any) {
            error.value = e.message || "Erro ao excluir template";
            throw e;
        }
    };

    const duplicateTemplate = async (id: string) => {
        const original = templates.value.find((t) => t.id === id);
        if (!original) {
            throw new Error("Template nao encontrado");
        }
        try {
            const created = await whatsappService.createTemplate({
                event_type: original.event_type,
                body: `${original.body}\n\n(copia)`,
                is_active: original.is_active,
            });
            templates.value.push(created);
            return created;
        } catch (e: any) {
            error.value = e.message || "Erro ao duplicar template";
            throw e;
        }
    };

    const getTemplatesByEventType = computed(() => {
        return (eventType: string): Template[] => {
            return templates.value.filter((t) => t.event_type === eventType);
        };
    });

    return {
        templates,
        isLoading,
        error,
        fetchTemplates,
        saveTemplate,
        deleteTemplate,
        duplicateTemplate,
        getTemplatesByEventType,
    };
}
