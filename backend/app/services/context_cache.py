"""
Context Cache Service
Cache de contexto para reduzir chamadas repetidas ao Firestore e APIs externas.
Usa LRU (Least Recently Used) com TTL para garantir dados frescos.
"""
import asyncio
import time
from typing import Any, Dict, Optional, Tuple
from collections import OrderedDict
import hashlib


class LRUCache:
    """
    Implementação simples de cache LRU com TTL.
    Thread-safe para uso assíncrono.
    """
    
    def __init__(self, max_size: int = 1000, default_ttl_seconds: int = 300):
        self._cache: OrderedDict[str, Tuple[Any, float]] = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl_seconds
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Obtém valor do cache. Retorna None se não existir ou expirado.
        """
        async with self._lock:
            if key not in self._cache:
                return None
            
            value, expiry = self._cache[key]
            
            # Verifica se expirou
            if time.time() > expiry:
                del self._cache[key]
                return None
            
            # Move para o final (mais recente)
            self._cache.move_to_end(key)
            return value
    
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """
        Define valor no cache com TTL opcional.
        """
        async with self._lock:
            ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            expiry = time.time() + ttl
            
            # Se já existe, remove para atualizar posição
            if key in self._cache:
                del self._cache[key]
            
            # Adiciona no final
            self._cache[key] = (value, expiry)
            
            # Remove itens mais antigos se exceder tamanho máximo
            while len(self._cache) > self._max_size:
                self._cache.popitem(last=False)
    
    async def delete(self, key: str) -> None:
        """Remove item do cache."""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
    
    async def clear(self) -> None:
        """Limpa todo o cache."""
        async with self._lock:
            self._cache.clear()
    
    async def cleanup_expired(self) -> int:
        """
        Remove itens expirados. Retorna quantidade removida.
        """
        async with self._lock:
            now = time.time()
            expired_keys = [
                key for key, (_, expiry) in self._cache.items()
                if now > expiry
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            return len(expired_keys)
    
    def size(self) -> int:
        """Retorna tamanho atual do cache."""
        return len(self._cache)


class ContextCache:
    """
    Serviço de cache de contexto para a assistente AI.
    Cache dados de pacientes, agenda, financeiro, etc.
    """
    
    def __init__(self):
        # Cache principal: 1000 itens, 5 minutos de TTL
        self._cache = LRUCache(max_size=1000, default_ttl_seconds=300)
        
        # Cache rápido para dados muito acessados: 100 itens, 1 minuto
        self._hot_cache = LRUCache(max_size=100, default_ttl_seconds=60)
        
        # Estatísticas
        self._hits = 0
        self._misses = 0
        self._sets = 0
    
    def _make_key(self, prefix: str, *args) -> str:
        """Cria chave única para cache."""
        key_parts = [prefix] + [str(arg) for arg in args]
        key_string = ":".join(key_parts)
        return hashlib.sha256(key_string.encode()).hexdigest()[:32]
    
    async def get_patient_data(
        self,
        tenant_id: str,
        patient_id: str,
        use_hot_cache: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Obtém dados do paciente do cache.
        
        Args:
            tenant_id: ID do tenant (psicólogo)
            patient_id: ID do paciente
            use_hot_cache: Se True, usa cache rápido para pacientes recentes
        
        Returns:
            Dados do paciente ou None
        """
        cache = self._hot_cache if use_hot_cache else self._cache
        key = self._make_key("patient", tenant_id, patient_id)
        
        data = await cache.get(key)
        
        if data is not None:
            self._hits += 1
        else:
            self._misses += 1
        
        return data
    
    async def set_patient_data(
        self,
        tenant_id: str,
        patient_id: str,
        data: Dict[str, Any],
        ttl_seconds: int = 300
    ) -> None:
        """
        Cache dados do paciente.
        
        Args:
            tenant_id: ID do tenant
            patient_id: ID do paciente
            data: Dados do paciente
            ttl_seconds: TTL em segundos
        """
        await self._cache.set(
            self._make_key("patient", tenant_id, patient_id),
            data,
            ttl_seconds=ttl_seconds
        )
        self._sets += 1
    
    async def get_agenda_data(
        self,
        tenant_id: str,
        date: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Obtém dados da agenda para uma data específica.
        
        Args:
            tenant_id: ID do tenant
            date: Data em formato YYYY-MM-DD
        
        Returns:
            Dados da agenda ou None
        """
        key = self._make_key("agenda", tenant_id, date)
        data = await self._cache.get(key)
        
        if data is not None:
            self._hits += 1
        else:
            self._misses += 1
        
        return data
    
    async def set_agenda_data(
        self,
        tenant_id: str,
        date: str,
        data: Dict[str, Any],
        ttl_seconds: int = 120  # Agenda expira mais rápido (2 min)
    ) -> None:
        """Cache dados da agenda."""
        await self._cache.set(
            self._make_key("agenda", tenant_id, date),
            data,
            ttl_seconds=ttl_seconds
        )
        self._sets += 1
    
    async def get_finance_summary(
        self,
        tenant_id: str,
        month: str,  # YYYY-MM
    ) -> Optional[Dict[str, Any]]:
        """Obtém resumo financeiro do mês."""
        key = self._make_key("finance", tenant_id, month)
        data = await self._cache.get(key)
        
        if data is not None:
            self._hits += 1
        else:
            self._misses += 1
        
        return data
    
    async def set_finance_summary(
        self,
        tenant_id: str,
        month: str,
        data: Dict[str, Any],
        ttl_seconds: int = 300
    ) -> None:
        """Cache resumo financeiro."""
        await self._cache.set(
            self._make_key("finance", tenant_id, month),
            data,
            ttl_seconds=ttl_seconds
        )
        self._sets += 1
    
    async def get_whatsapp_status(
        self,
        tenant_id: str,
    ) -> Optional[str]:
        """Obtém status do WhatsApp (conectado/desconectado)."""
        key = self._make_key("whatsapp", tenant_id)
        status = await self._hot_cache.get(key)
        
        if status is not None:
            self._hits += 1
        else:
            self._misses += 1
        
        return status
    
    async def set_whatsapp_status(
        self,
        tenant_id: str,
        status: str,
        ttl_seconds: int = 60  # Status WhatsApp expira rápido (1 min)
    ) -> None:
        """Cache status do WhatsApp."""
        await self._hot_cache.set(
            self._make_key("whatsapp", tenant_id),
            status,
            ttl_seconds=ttl_seconds
        )
        self._sets += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do cache."""
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0.0
        
        return {
            "hits": self._hits,
            "misses": self._misses,
            "sets": self._sets,
            "hit_rate_percent": round(hit_rate, 2),
            "cache_size": self._cache.size(),
            "hot_cache_size": self._hot_cache.size(),
        }
    
    async def invalidate_patient(self, tenant_id: str, patient_id: str) -> None:
        """Invalida cache de um paciente específico."""
        await self._cache.delete(self._make_key("patient", tenant_id, patient_id))
        await self._hot_cache.delete(self._make_key("patient", tenant_id, patient_id))
    
    async def invalidate_agenda(self, tenant_id: str, date: str) -> None:
        """Invalida cache da agenda para uma data."""
        await self._cache.delete(self._make_key("agenda", tenant_id, date))
    
    async def clear_all(self) -> None:
        """Limpa todo o cache."""
        await self._cache.clear()
        await self._hot_cache.clear()


# Singleton global
context_cache = ContextCache()


async def cleanup_cache_periodically(interval_seconds: int = 60):
    """
    Task de fundo para limpar itens expirados periodicamente.
    Deve ser iniciada junto com a aplicação.
    """
    while True:
        await asyncio.sleep(interval_seconds)
        expired = await context_cache._cache.cleanup_expired()
        hot_expired = await context_cache._hot_cache.cleanup_expired()
        
        if expired > 0 or hot_expired > 0:
            print(f"[ContextCache] Cleanup: {expired} + {hot_expired} expired items removed")
