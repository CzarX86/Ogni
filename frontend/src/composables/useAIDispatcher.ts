import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { toast } from '@/components/ui/sonner';
import { api } from '../services/api';

export type AIPermissions = {
  navigate: boolean;
  click: boolean;
  fill_form: boolean;
};

const permissions = ref<AIPermissions>({
  navigate: false,
  click: false,
  fill_form: false,
});

const showAuthModal = ref(false);
const pendingAction = ref<{ type: string; data: any } | null>(null);
const sensitiveKeywords = ['excluir', 'deletar', 'remover', 'cancelar', 'apagar', 'delete', 'remove', 'cancel'];
const ACTION_EXECUTION_TIMEOUT_MS = 6000;

const requiresExplicitConfirmation = (action: { type: string; data: any }) => {
  if (!action || !action.type) return false;

  if (action.type === 'click') {
    const text = String(action?.data?.text || action?.data?.id || '').toLowerCase();
    return sensitiveKeywords.some((keyword) => text.includes(keyword));
  }

  if (action.type === 'navigate') {
    const path = String(action?.data?.path || '').toLowerCase();
    return sensitiveKeywords.some((keyword) => path.includes(keyword));
  }

  return false;
};

/**
 * useAIDispatcher - Executes UI actions suggested by the AI with LGPD authorization.
 */
export function useAIDispatcher() {
  const router = useRouter();

  // Load initial permissions from settings if available (cached for the session)
  const initializePermissions = (initial?: Partial<AIPermissions>) => {
    if (initial) {
      permissions.value = { ...permissions.value, ...initial };
    }
  };

  const setPermission = async (type: keyof AIPermissions, enabled: boolean, persist = true) => {
    permissions.value[type] = enabled;
    if (persist) {
      try {
        await api.post('/psychologists/settings', { ai_ui_permissions: permissions.value });
      } catch (e) {
        console.error('Failed to persist AI permissions:', e);
      }
    }
  };

  const dispatchAction = async (action: { type: string; data: any }) => {
    const type = action.type as keyof AIPermissions | 'show_toast' | 'quick_replies';
    
    if (type === 'show_toast') {
        toast(action.data.message || action.data);
        return;
    }

    // quick_replies is rendered by the chat widget itself.
    if (type === 'quick_replies') {
      return;
    }

    // Check LGPD Authorization
    if (permissions.value[type as keyof AIPermissions] !== true) {
      console.log(`[AIDispatcher] Action ${type} blocked. Requesting authorization.`);
      pendingAction.value = action;
      showAuthModal.value = true;
      return;
    }

    if (requiresExplicitConfirmation(action)) {
      const label = action?.data?.text || action?.data?.id || action?.data?.path || action.type;
      const confirmed = window.confirm(`A IA solicitou uma ação sensível (${label}). Confirmar execução agora?`);
      if (!confirmed) {
        toast.info('Ação sensível cancelada.');
        return;
      }
    }

    console.log(`[AIDispatcher] Executing authorized action: ${action.type}`, action.data);

    // Helper to wait for an element to appear (for chained actions after navigation)
    const waitForElement = async (
      selector: string,
      findFn: (els: HTMLElement[]) => HTMLElement | null,
      timeout = ACTION_EXECUTION_TIMEOUT_MS,
    ): Promise<HTMLElement | null> => {
      const start = Date.now();
      while (Date.now() - start < timeout) {
        const els = Array.from(document.querySelectorAll(selector)) as HTMLElement[];
        const found = findFn(els);
        if (found) return found;
        await new Promise(resolve => setTimeout(resolve, 100));
      }
      return null;
    };

    switch (action.type) {
      case 'navigate':
        if (action.data.path) {
          router.push(action.data.path);
          // Small delay to allow route change to start
          await new Promise(resolve => setTimeout(resolve, 100));
        }
        break;

      case 'click':
        const targetId = action.data.id;
        const targetText = action.data.text;
        
        const clickEl = await waitForElement(
          'button, a, [role="button"]',
          (els) => {
            if (targetId) {
              const el = document.getElementById(targetId);
              if (el) return el;
            }
            if (targetText) {
              return els.find(b => 
                b.textContent?.toLowerCase().includes(targetText.toLowerCase()) || 
                b.getAttribute('aria-label')?.toLowerCase().includes(targetText.toLowerCase())
              ) || null;
            }
            return null;
          }
        );

        if (clickEl) {
          clickEl.click();
          toast.success(`Assistente clicou em: ${targetText || targetId}`);
        } else {
          console.warn(`[AIDispatcher] Element not found for click (timed out):`, action.data);
          const label = targetText || targetId || 'ação solicitada';
          toast.error(`Nao foi possivel executar ${label} dentro do prazo.`);
        }
        break;

      case 'fill_form':
        const fields = action.data.fields || action.data;
        for (const [key, value] of Object.entries(fields)) {
          const targetInput = await waitForElement(
            'input, textarea, select',
            (els) => {
              return (els as (HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement)[]).find(input => {
                const id = input.id;
                const label = document.querySelector(`label[for="${id}"]`)?.textContent?.toLowerCase() || '';
                const placeholder = (input as any).placeholder?.toLowerCase() || '';
                const name = input.name?.toLowerCase() || '';
                
                return label.includes(key.toLowerCase()) || 
                       placeholder.includes(key.toLowerCase()) || 
                       name.includes(key.toLowerCase()) ||
                       id.includes(key.toLowerCase());
              }) || null;
            }
          ) as HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;

          if (targetInput) {
            targetInput.value = String(value);
            targetInput.dispatchEvent(new Event('input', { bubbles: true }));
            targetInput.dispatchEvent(new Event('change', { bubbles: true }));
          }
        }
        toast.info('Dados preenchidos pela Assistente');
        break;

      default:
        console.warn(`[AIDispatcher] Unknown action type: ${action.type}`);
        toast.error(`Ação não suportada: ${action.type}`);
    }
  };

  const resolvePendingAction = async (authorizeFuture: boolean) => {
    if (!pendingAction.value) return;
    
    const type = pendingAction.value.type as keyof AIPermissions;
    if (authorizeFuture) {
      await setPermission(type, true);
    }
    
    // Execute the action onceauthorized (or just run it for this time)
    const actionToRun = pendingAction.value;
    pendingAction.value = null;
    showAuthModal.value = false;
    
    // Temporarily bypass permission check for this specific execution if not persistent
    if (!authorizeFuture) {
        const originalPermission = permissions.value[type];
        permissions.value[type] = true;
        await dispatchAction(actionToRun);
        permissions.value[type] = originalPermission;
    } else {
        await dispatchAction(actionToRun);
    }
  };

  return { 
    dispatchAction, 
    showAuthModal, 
    pendingAction, 
    resolvePendingAction,
    initializePermissions,
    permissions
  };
}
