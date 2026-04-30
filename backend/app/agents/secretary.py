from typing import Optional, List, Dict, Any
from agno.agent import Agent
from app.services.ai_model_factory import create_ai_model
from app.services.ai_execution import run_with_deadline
from app.services.usage_tracker import usage_tracker
from app.services.agent_manager import get_agent_manager
from app.services.context_cache import context_cache
from app.services.parallel_tool_executor import ContextGatherer, get_parallel_executor
from app.agents.tools.scheduler import SchedulerTools
from app.agents.tools.patients import PatientTools
from app.agents.tools.financial import FinancialTools
from app.agents.tools.bridge import BridgeTools
from app.agents.tools.whatsapp import WhatsAppTools
from app.agents.tools.invitations import InvitationTools
from app.agents.prompts import (
    get_secretary_system_prompt,
    get_secretary_description,
    get_secretary_additional_instructions,
)
from app.agents.tools.memory import MemoryTools
from app.agents.tools.knowledge import ClinicalKnowledgeTools
from app.services.firebase import firebase_service
from agno.db.firestore import FirestoreDb
from datetime import datetime
import os
import json
import time
import logging
import inspect
from functools import wraps

# Logger de performance
logger = logging.getLogger("ai_performance")

# Modelos AI por tipo de tarefa
FAST_MODEL_ID = os.getenv("AI_FAST_MODEL_ID", "gpt-3.5-turbo")
COMPLEX_MODEL_ID = os.getenv("AI_COMPLEX_MODEL_ID", "deepseek-chat")

class RorschSecretary:
    def __init__(self, tenant_id: str, model_id: Optional[str] = None, user_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.user_id = user_id or tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        self.actions = []  # List to collect UI actions during a run
        
        # Tools
        self.scheduler_tools = SchedulerTools(tenant_id)
        self.patient_tools = PatientTools(tenant_id)
        self.financial_tools = FinancialTools(tenant_id)
        self.bridge_tools = BridgeTools(self.actions)
        self.whatsapp_tools = WhatsAppTools(tenant_id)
        self.invitation_tools = InvitationTools(tenant_id)
        self.memory_tools = MemoryTools(tenant_id)
        self.knowledge_tools = ClinicalKnowledgeTools(tenant_id)

        # Configuration and Model Setup
        self.provider, model = create_ai_model(model_id=model_id)

        # Dynamic instructions
        current_time = datetime.now()
        day_of_week = current_time.strftime("%A")
        formatted_date = current_time.strftime("%Y-%m-%d")
        formatted_time = current_time.strftime("%H:%M")
        
        # Fetch Tenant Configurations
        tenant_config = {}
        try:
            config_doc = firebase_service.db.collection("tenant_configs").document(tenant_id).get()
            if config_doc.exists:
                tenant_config = config_doc.to_dict()
        except Exception as e:
            print(f"Error fetching tenant config: {e}")

        custom_instructions = tenant_config.get("custom_instructions", "")
        enabled_tool_keys = tenant_config.get("enabled_tools", None) # If None, all are enabled

        system_prompt = get_secretary_system_prompt(day_of_week, formatted_date, formatted_time)
        if custom_instructions:
            system_prompt += f"\n\n<instrucoes_personalizadas_do_psicologo>\n{custom_instructions}\n</instrucoes_personalizadas_do_psicologo>"

        # Storage and Memory
        storage = FirestoreDb(
            db_client=firebase_service.db,
            session_collection="ai_sessions"
        )

        # Build Tool List with Feature Flags
        all_tools = {
            "scheduler": [
                self.scheduler_tools.list_appointments, 
                self.scheduler_tools.check_availability,
                self.scheduler_tools.cancel_mass_appointments,
                self.scheduler_tools.update_slot_status,
                self.scheduler_tools.scan_agenda_for_nudges
            ],
            "patients": [
                self.patient_tools.search_patients,
                self.patient_tools.get_patient_details,
                self.patient_tools.add_evolution_note,
                self.patient_tools.analyze_patient_trends,
                self.patient_tools.create_patient
            ],
            "financial": [
                self.financial_tools.get_financial_summary,
                self.financial_tools.create_financial_record
            ],
            "ui": [
                self.bridge_tools.suggest_ui_action,
                self.bridge_tools.suggest_quick_replies
            ],
            "whatsapp": [
                self.whatsapp_tools.send_whatsapp_message,
                self.whatsapp_tools.check_whatsapp_connection
            ],
            "invitations": [
                self.invitation_tools.send_registration_invitation
            ],
            "memory": [
                self.memory_tools.store_preference,
                self.memory_tools.get_preferences,
                self.memory_tools.forget_preference,
                self.memory_tools.update_preference
            ],
            "knowledge": [
                self.knowledge_tools.search_clinical_knowledge
            ]
        }

        selected_tools = []
        if enabled_tool_keys is None:
            # All enabled
            for tool_list in all_tools.values():
                selected_tools.extend(tool_list)
        else:
            for key in enabled_tool_keys:
                if key in all_tools:
                    selected_tools.extend(all_tools[key])
            # UI and Memory tools are usually essential for the system to work well, 
            # but we follow the user's list if provided strictly. 
            # Let's ensure 'ui' and 'memory' are included if not specified? 
            # For now, we trust the tenant_config.
        selected_tools = [self._wrap_tool_for_audit(tool_fn) for tool_fn in selected_tools]

        self.agent = Agent(
            model=model,
            db=storage,
            session_id=self.tenant_id,
            add_history_to_context=True,
            num_history_messages=20,
            description=get_secretary_description(),
            instructions=[system_prompt] + get_secretary_additional_instructions(),
            tools=selected_tools,
            markdown=True
        )
    def _wrap_tool_for_audit(self, tool_fn):
        tool_name = getattr(tool_fn, "__name__", "unknown_tool")
        tool_qualname = getattr(tool_fn, "__qualname__", tool_name)

        if inspect.iscoroutinefunction(tool_fn):
            @wraps(tool_fn)
            async def _async_wrapped(*args, **kwargs):
                started = time.perf_counter()
                success = False
                result = None
                error_message = None
                try:
                    result = await tool_fn(*args, **kwargs)
                    success = True
                    return result
                except Exception as exc:
                    error_message = str(exc)
                    raise
                finally:
                    duration_ms = (time.perf_counter() - started) * 1000
                    usage_tracker.log_tool_call(
                        tenant_id=self.tenant_id,
                        user_id=self.user_id,
                        agent_name="VirtualSecretary",
                        tool_name=tool_name,
                        tool_args={"args": args, "kwargs": kwargs},
                        result=result,
                        duration_ms=duration_ms,
                        success=success,
                        error_message=error_message,
                        metadata={
                            "tool_qualname": tool_qualname,
                            "tool_module": getattr(tool_fn, "__module__", None),
                        },
                    )

            return _async_wrapped

        @wraps(tool_fn)
        def _sync_wrapped(*args, **kwargs):
            started = time.perf_counter()
            success = False
            result = None
            error_message = None
            try:
                result = tool_fn(*args, **kwargs)
                success = True
                return result
            except Exception as exc:
                error_message = str(exc)
                raise
            finally:
                duration_ms = (time.perf_counter() - started) * 1000
                usage_tracker.log_tool_call(
                    tenant_id=self.tenant_id,
                    user_id=self.user_id,
                    agent_name="VirtualSecretary",
                    tool_name=tool_name,
                    tool_args={"args": args, "kwargs": kwargs},
                    result=result,
                    duration_ms=duration_ms,
                    success=success,
                    error_message=error_message,
                    metadata={
                        "tool_qualname": tool_qualname,
                        "tool_module": getattr(tool_fn, "__module__", None),
                    },
                )

        return _sync_wrapped

    def _build_context_block(self, context: Optional[Dict[str, Any]]) -> Optional[str]:
        if not context:
            return None

        page = str(context.get("page") or "").strip()
        path = str(context.get("path") or "").strip()
        dom_context = context.get("dom_context")

        dom_serialized = ""
        if isinstance(dom_context, (dict, list)):
            dom_serialized = json.dumps(dom_context, ensure_ascii=False)
        elif isinstance(dom_context, str):
            dom_serialized = dom_context

        if len(dom_serialized) > 1800:
            dom_serialized = dom_serialized[:1800] + "..."

        parts = []
        if page:
            parts.append(f"page={page}")
        if path:
            parts.append(f"path={path}")
        if dom_serialized:
            parts.append(f"dom_context={dom_serialized}")

        if not parts:
            return None

        return "<ui_context>\n" + "\n".join(parts) + "\n</ui_context>"

    async def get_response(
        self,
        user_message: str,
        images: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
        model_id: Optional[str] = None,  # NOVO: respeita preferência do usuário
    ):
        start_time = time.perf_counter()
        logger.info(f"[Secretary] Starting get_response | message_len={len(user_message)}")
        
        # Classifica complexidade da mensagem para timeout dinâmico
        is_simple_message = self._is_simple_message(user_message)
        timeout_seconds = self._get_timeout_for_message(user_message)
        logger.info(f"[Secretary] Message classified | simple={is_simple_message} | timeout={timeout_seconds}s")
        
        # Usa model_id passado como parâmetro (preferência do usuário)
        # Só seleciona automaticamente se não foi passado
        if model_id:
            selected_model = model_id
            logger.info(f"[Secretary] Using user-preferred model | model={selected_model}")
        else:
            # Fallback: seleciona baseado na complexidade (apenas se não tiver preferência)
            selected_model = self._select_model_for_message(user_message)
            logger.info(f"[Secretary] Auto-selected model (no preference) | model={selected_model}")
        
        # Pula context gathering para mensagens simples (ganho de performance)
        context_data = None
        if not is_simple_message:
            logger.info(f"[Secretary] Gathering context...")
            # Coleta contexto em paralelo ANTES de chamar a AI
            context_data = await self._gather_context_parallel(user_message, context)
            logger.info(f"[Secretary] Context gathered | duration={context_data.get('duration_ms', 0):.0f}ms")
        
        # Constrói contexto com dados coletados
        context_block = self._build_context_block(context)
        if context_data:
            context_block = self._merge_context(context_block, context_data)
        
        run_input = user_message if not context_block else f"{user_message}\n\n{context_block}"
        logger.info(f"[Secretary] Calling AI model...")

        # Tracking AI activity
        with self.agent_manager.track("VirtualSecretary"):
            # This agent uses async tools (e.g. WhatsApp), so execution must be async.
            response = await run_with_deadline(
                operation="VirtualSecretary.get_response",
                call=lambda: self.agent.arun(run_input, images=images),
                max_attempts=1,
                deadline_seconds=timeout_seconds,
            )
        
        logger.info(f"[Secretary] AI response received")
        
        # Calcula duração total
        duration_seconds = time.perf_counter() - start_time
        logger.info(f"[Secretary] Total duration | {duration_seconds:.3f}s")

        # Logging usage com métricas de performance
        input_tokens, output_tokens = usage_tracker.extract_token_usage(response=response)

        usage_log = usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            agent_name="VirtualSecretary",
            function_name="get_response",
            model=self.agent.model.id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider,
            call_type="chat",
            context_type="chat",
            input_text=run_input,
            output_text=response.content,
            metadata={
                "actions_count": len(self.actions),
                "context_page": context.get("page") if isinstance(context, dict) else None,
                "context_path": context.get("path") if isinstance(context, dict) else None,
                "message_complexity": "simple" if is_simple_message else "complex",
                "timeout_seconds": timeout_seconds,
                "duration_seconds": round(duration_seconds, 3),
                "model_id": selected_model,
                "context_gathering_duration_ms": context_data.get("duration_ms", 0) if context_data else 0,
                "context_cache_hits": context_data.get("cache_hits", 0) if context_data else 0,
            },
        )
        
        # Log de performance
        cache_stats = context_cache.get_stats()
        logger.info(
            f"Chat response | duration={duration_seconds:.3f}s | "
            f"message_len={len(user_message)} | complexity={'simple' if is_simple_message else 'complex'} | "
            f"model={selected_model} | tokens_in={input_tokens} | tokens_out={output_tokens} | "
            f"cache_hit_rate={cache_stats['hit_rate_percent']}%"
        )

        return response.content, self.actions, usage_log.id
    
    async def _gather_context_parallel(
        self,
        user_message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Coleta contexto em paralelo antes de chamar a AI.
        Retorna dados de WhatsApp, agenda, financeiro, etc.
        """
        # Só coleta contexto para mensagens que precisam
        needs_context = self._message_needs_context(user_message)
        if not needs_context:
            return None
        
        gatherer = ContextGatherer(self.tenant_id)
        
        try:
            result = await gatherer.gather_context(
                whatsapp_tools=self.whatsapp_tools,
                agenda_data_getter=self._get_agenda_data,
                finance_data_getter=self._get_finance_data,
                include_whatsapp=True,
                include_agenda=True,
                include_finance=False,  # Só se mencionar financeiro
                include_patients=False,  # Só se mencionar pacientes
            )
            
            # Compila dados coletados
            context_dict = {}
            for res in result.results:
                if res.success and res.result:
                    context_dict[res.tool_name] = res.result
            
            return {
                "data": context_dict,
                "duration_ms": result.total_duration_ms,
                "cache_hits": result.cache_hit_count,
                "successful_tools": result.successful_count,
            }
        
        except Exception as e:
            logger.error(f"Error gathering context: {e}", exc_info=True)
            return None
    
    def _message_needs_context(self, message: str) -> bool:
        """Verifica se a mensagem precisa de contexto (agenda, pacientes, etc)."""
        if not message:
            return False
        
        message_lower = message.lower()
        context_keywords = [
            'agenda', 'consulta', 'paciente', 'pacientes', 'horário',
            'financeiro', 'pagamento', 'sessão', 'relatório',
            'hoje', 'amanhã', 'próximo', 'resumo',
        ]
        
        return any(kw in message_lower for kw in context_keywords)
    
    def _select_model_for_message(self, message: str) -> str:
        """
        Seleciona modelo AI baseado na complexidade.
        - Mensagens simples: modelo rápido (gpt-3.5-turbo)
        - Mensagens complexas: modelo potente (deepseek-chat)
        """
        if self._is_simple_message(message):
            return FAST_MODEL_ID
        return COMPLEX_MODEL_ID
    
    def _merge_context(
        self,
        original_context: Optional[str],
        gathered_data: Dict[str, Any]
    ) -> str:
        """Funde contexto original com dados coletados em paralelo."""
        parts = []
        
        if original_context:
            parts.append(original_context)
        
        data = gathered_data.get("data", {})
        
        # Adiciona contexto de WhatsApp
        if "whatsapp_status" in data:
            parts.append(f"<whatsapp_status>{data['whatsapp_status']}</whatsapp_status>")
        
        # Adiciona contexto de Agenda
        if "agenda_today" in data:
            agenda = data["agenda_today"]
            parts.append(f"<agenda_today>{json.dumps(agenda, ensure_ascii=False)}</agenda_today>")
        
        # Adiciona contexto de Financeiro
        if "finance_summary" in data:
            finance = data["finance_summary"]
            parts.append(f"<finance_summary>{json.dumps(finance, ensure_ascii=False)}</finance_summary>")
        
        # Adiciona contexto de Pacientes
        if "patients_list" in data:
            patients = data["patients_list"]
            parts.append(f"<patients_count>{len(patients) if isinstance(patients, list) else 'N/A'}</patients_count>")
        
        return "\n\n".join(parts)
    
    async def _get_agenda_data(self, date: str) -> Dict[str, Any]:
        """Obtém dados da agenda para uma data."""
        try:
            # Usa patient_tools para buscar agenda
            # Implementação depende da estrutura existente
            return {"date": date, "appointments": []}
        except Exception as e:
            logger.error(f"Error getting agenda data: {e}")
            return {"date": date, "appointments": [], "error": str(e)}
    
    async def _get_finance_data(self, month: str) -> Dict[str, Any]:
        """Obtém resumo financeiro do mês."""
        try:
            # Usa financial_tools para buscar resumo
            return {"month": month, "total": 0, "pending": 0}
        except Exception as e:
            logger.error(f"Error getting finance data: {e}")
            return {"month": month, "total": 0, "pending": 0, "error": str(e)}
    
    @staticmethod
    def _is_simple_message(message: str) -> bool:
        """
        Classifica se a mensagem é simples (resposta rápida) ou complexa.
        Mensagens simples: < 5 palavras, sem perguntas complexas, sem comandos.
        """
        if not message:
            return True
        
        # Remove pontuação e normaliza
        clean_message = message.lower().strip()
        words = clean_message.split()
        
        # Mensagens curtas (< 5 palavras) são consideradas simples
        if len(words) < 5:
            return True
        
        # Palavras-chave que indicam complexidade
        complex_keywords = [
            'relatório', 'resumo', 'análise', 'lista', 'todos',
            'buscar', 'procurar', 'encontre', 'mostre',
            'como', 'por que', 'quando', 'onde', 'qual',
            'explicar', 'detalhar', 'comparar', 'criar',
        ]
        
        # Verifica se contém palavras complexas
        has_complex_keyword = any(kw in clean_message for kw in complex_keywords)
        
        # Mensagens sem palavras complexas e com < 10 palavras são simples
        return not has_complex_keyword and len(words) < 10
    
    @staticmethod
    def _get_timeout_for_message(message: str) -> int:
        """
        Retorna o timeout em segundos baseado na complexidade da mensagem.
        - Mensagens simples: 30s (tempo generoso para API)
        - Mensagens médias: 30s
        - Mensagens complexas: 30s
        """
        # Timeout único de 30s para todos os casos (debug)
        return 30
