/**
 * useDOMScout - Scans the current page for interactive elements to provide
 * semantic context to the AI Assistant.
 */
export function useDOMScout() {
  const getSemanticContext = () => {
    const elements = document.querySelectorAll('button, a, input, select, textarea, [role="button"], [data-ai-action]');
    const context: string[] = [];
    
    // Get visible text and basic info
    elements.forEach((el) => {
      // Basic visibility check
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || (el as HTMLElement).offsetParent === null) return;

      const tag = el.tagName.toLowerCase();
      const type = (el as any).type || '';
      const text = (el.textContent || (el as any).placeholder || (el as any).value || '').trim();
      const id = el.id;
      const ariaLabel = el.getAttribute('aria-label');
      
      let description = '';
      
      if (tag === 'button' || el.getAttribute('role') === 'button') {
        description = `Botão: "${text || ariaLabel || 'Sem texto'}"`;
      } else if (tag === 'a') {
        description = `Link: "${text || ariaLabel || 'Sem texto'}"`;
      } else if (tag === 'input' || tag === 'textarea') {
        const label = document.querySelector(`label[for="${id}"]`)?.textContent || '';
        description = `Campo (${type}): "${label || text || (el as any).placeholder || 'Sem identificação'}"`;
      } else if (tag === 'select') {
        const label = document.querySelector(`label[for="${id}"]`)?.textContent || '';
        description = `Seleção: "${label || 'Sem identificação'}"`;
      }

      if (description && !context.includes(description)) {
        context.push(description);
      }
    });

    if (context.length === 0) return 'Nenhuma interação direta mapeada nesta tela.';
    
    return `Elementos interativos nesta página:\n- ${context.join('\n- ')}`;
  };

  return { getSemanticContext };
}
