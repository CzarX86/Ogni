"""
Parallel Tool Execution Service
Executa ferramentas da AI em paralelo para reduzir latência.
"""
import asyncio
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
import logging

logger = logging.getLogger("ai_performance")


@dataclass
class ToolExecutionResult:
    """Resultado da execução de uma ferramenta."""
    tool_name: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    from_cache: bool = False


@dataclass
class ParallelExecutionResult:
    """Resultado da execução paralela de múltiplas ferramentas."""
    results: List[ToolExecutionResult] = field(default_factory=list)
    total_duration_ms: float = 0.0
    successful_count: int = 0
    failed_count: int = 0
    cache_hit_count: int = 0


class ParallelToolExecutor:
    """
    Executa ferramentas em paralelo com timeout individual e cache.
    
    Uso:
        executor = ParallelToolExecutor()
        tasks = [
            ("whatsapp_status", check_whatsapp(), {"timeout": 3}),
            ("agenda", get_agenda_today(), {"timeout": 2}),
            ("finance", get_finance_summary(), {"timeout": 3}),
        ]
        result = await executor.execute_parallel(tasks)
    """
    
    def __init__(self, default_timeout: float = 5.0):
        self.default_timeout = default_timeout
        self._semaphore: Optional[asyncio.Semaphore] = None
    
    async def execute_parallel(
        self,
        tasks: List[Tuple[str, Coroutine[Any, Any, Any], Dict[str, Any]]],
        max_concurrency: int = 10,
    ) -> ParallelExecutionResult:
        """
        Executa múltiplas tarefas em paralelo.
        
        Args:
            tasks: Lista de tuplas (nome, coroutine, kwargs)
                   kwargs pode conter 'timeout' e 'cache_key'
            max_concurrency: Máximo de tarefas executando simultaneamente
        
        Returns:
            ParallelExecutionResult com todos os resultados
        """
        start_time = time.perf_counter()
        self._semaphore = asyncio.Semaphore(max_concurrency)
        
        # Cria tasks com semaphore para limitar concorrência
        async def run_with_semaphore(
            name: str,
            coro: Coroutine,
            kwargs: Dict[str, Any]
        ) -> ToolExecutionResult:
            async with self._semaphore:
                return await self._execute_single(name, coro, kwargs)
        
        # Executa todas em paralelo
        coroutines = [
            run_with_semaphore(name, coro, kwargs)
            for name, coro, kwargs in tasks
        ]
        
        results = await asyncio.gather(*coroutines, return_exceptions=True)
        
        # Processa resultados
        execution_results = []
        for result in results:
            if isinstance(result, ToolExecutionResult):
                execution_results.append(result)
            elif isinstance(result, Exception):
                # Task falhou com exceção não tratada
                execution_results.append(ToolExecutionResult(
                    tool_name="unknown",
                    success=False,
                    error=str(result),
                    duration_ms=0.0
                ))
        
        # Calcula estatísticas
        total_duration = (time.perf_counter() - start_time) * 1000
        successful = sum(1 for r in execution_results if r.success)
        failed = sum(1 for r in execution_results if not r.success)
        cache_hits = sum(1 for r in execution_results if r.from_cache)
        
        return ParallelExecutionResult(
            results=execution_results,
            total_duration_ms=total_duration,
            successful_count=successful,
            failed_count=failed,
            cache_hit_count=cache_hits,
        )
    
    async def _execute_single(
        self,
        name: str,
        coro: Coroutine,
        kwargs: Dict[str, Any]
    ) -> ToolExecutionResult:
        """Executa uma única ferramenta com timeout e tratamento de erro."""
        timeout = kwargs.get("timeout", self.default_timeout)
        cache_key = kwargs.get("cache_key")
        
        # Tenta obter do cache primeiro
        if cache_key:
            from app.services.context_cache import context_cache
            cached_result = await context_cache._cache.get(cache_key)
            if cached_result is not None:
                logger.debug(f"[ParallelExecutor] Cache HIT: {name}")
                return ToolExecutionResult(
                    tool_name=name,
                    success=True,
                    result=cached_result,
                    duration_ms=0.0,
                    from_cache=True
                )
        
        # Executa a ferramenta
        start_time = time.perf_counter()
        try:
            result = await asyncio.wait_for(coro, timeout=timeout)
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            logger.debug(
                f"[ParallelExecutor] {name} completed in {duration_ms:.2f}ms"
            )
            
            # Cache o resultado se tiver cache_key
            if cache_key and result is not None:
                from app.services.context_cache import context_cache
                ttl = kwargs.get("cache_ttl", 300)
                await context_cache._cache.set(cache_key, result, ttl_seconds=ttl)
            
            return ToolExecutionResult(
                tool_name=name,
                success=True,
                result=result,
                duration_ms=duration_ms
            )
        
        except asyncio.TimeoutError:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                f"[ParallelExecutor] {name} timed out after {timeout}s"
            )
            
            return ToolExecutionResult(
                tool_name=name,
                success=False,
                error=f"Timeout after {timeout}s",
                duration_ms=duration_ms
            )
        
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                f"[ParallelExecutor] {name} failed: {str(e)}",
                exc_info=True
            )
            
            return ToolExecutionResult(
                tool_name=name,
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )


class ContextGatherer:
    """
    Coleta contexto em paralelo para a AI.
    Reúne dados de WhatsApp, agenda, financeiro, etc.
    """
    
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.executor = ParallelToolExecutor(default_timeout=5.0)
    
    async def gather_context(
        self,
        whatsapp_tools=None,
        agenda_data_getter=None,
        finance_data_getter=None,
        patient_data_getter=None,
        include_whatsapp: bool = True,
        include_agenda: bool = True,
        include_finance: bool = True,
        include_patients: bool = False,
    ) -> ParallelExecutionResult:
        """
        Coleta contexto de múltiplas fontes em paralelo.
        
        Args:
            whatsapp_tools: Instância de WhatsAppTools
            agenda_data_getter: Callable que retorna agenda do dia
            finance_data_getter: Callable que retorna resumo financeiro
            patient_data_getter: Callable que retorna lista de pacientes
            include_*: Flags para incluir/excluir cada fonte
        
        Returns:
            ParallelExecutionResult com todos os dados coletados
        """
        from datetime import datetime
        from app.services.context_cache import context_cache
        
        tasks = []
        
        # WhatsApp status
        if include_whatsapp and whatsapp_tools:
            tasks.append((
                "whatsapp_status",
                whatsapp_tools.check_whatsapp_connection(),
                {
                    "timeout": 3.0,
                    "cache_key": f"whatsapp:{self.tenant_id}",
                    "cache_ttl": 60,  # 1 minuto
                }
            ))
        
        # Agenda do dia
        if include_agenda and agenda_data_getter:
            today = datetime.now().strftime("%Y-%m-%d")
            tasks.append((
                "agenda_today",
                agenda_data_getter(today),
                {
                    "timeout": 3.0,
                    "cache_key": f"agenda:{self.tenant_id}:{today}",
                    "cache_ttl": 120,  # 2 minutos
                }
            ))
        
        # Resumo financeiro
        if include_finance and finance_data_getter:
            current_month = datetime.now().strftime("%Y-%m")
            tasks.append((
                "finance_summary",
                finance_data_getter(current_month),
                {
                    "timeout": 4.0,
                    "cache_key": f"finance:{self.tenant_id}:{current_month}",
                    "cache_ttl": 300,  # 5 minutos
                }
            ))
        
        # Lista de pacientes (opcional, pode ser grande)
        if include_patients and patient_data_getter:
            tasks.append((
                "patients_list",
                patient_data_getter(),
                {
                    "timeout": 5.0,
                    "cache_key": f"patients:{self.tenant_id}:list",
                    "cache_ttl": 600,  # 10 minutos
                }
            ))
        
        # Executa em paralelo
        if not tasks:
            return ParallelExecutionResult()
        
        result = await self.executor.execute_parallel(tasks, max_concurrency=10)
        
        logger.info(
            f"[ContextGatherer] Collected context in {result.total_duration_ms:.2f}ms | "
            f"success={result.successful_count}/{len(tasks)} | "
            f"cache_hits={result.cache_hit_count}"
        )
        
        return result


# Singleton global
_parallel_executor: Optional[ParallelToolExecutor] = None


def get_parallel_executor() -> ParallelToolExecutor:
    """Obtém singleton do executor."""
    global _parallel_executor
    if _parallel_executor is None:
        _parallel_executor = ParallelToolExecutor(default_timeout=5.0)
    return _parallel_executor
