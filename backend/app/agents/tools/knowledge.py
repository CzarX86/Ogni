import json
from typing import Optional
from app.services.supabase import get_supabase_client
import re

class ClinicalKnowledgeTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def search_clinical_knowledge(self, query: str) -> str:
        """
        Searches for technical psychology knowledge, theories, or clinic-specific protocols.
        Use this when asked about therapeutic approaches, specific syndromes, or how to handle a case based on theory.

        Args:
            query (str): The clinical topic or question to search for.
        """
        try:
            tokens = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]+", (query or "").lower()) if len(t) >= 3]
            if not tokens:
                return "Forneça termos mais específicos para buscar conhecimento clínico."

            supabase = get_supabase_client()
            result = supabase.table("clinical_knowledge").select("*").eq("psychologist_id", self.tenant_id).limit(200).execute()

            if not result.data:
                return (
                    "Nenhum documento clínico indexado para este consultório ainda. "
                    "Importe materiais técnicos para habilitar respostas com base documental."
                )

            scored = []
            for item in result.data:
                title = str(item.get("title") or "Documento sem título")
                content = str(item.get("content") or "")
                source = str(item.get("source") or item.get("file_name") or item.get("id", ""))
                tags = item.get("tags") or []
                if isinstance(tags, list):
                    tags_text = " ".join([str(tag) for tag in tags])
                else:
                    tags_text = str(tags)

                haystack = f"{title} {tags_text} {content}".lower()
                score = 0
                for token in tokens:
                    # Peso maior para títulos/tags, menor para corpo.
                    score += title.lower().count(token) * 6
                    score += tags_text.lower().count(token) * 4
                    score += haystack.count(token)

                if score <= 0:
                    continue

                excerpt = content.strip().replace("\n", " ")
                if len(excerpt) > 220:
                    excerpt = excerpt[:220] + "..."

                scored.append({
                    "score": score,
                    "title": title,
                    "source": source,
                    "excerpt": excerpt or "Sem trecho disponível.",
                })

            if not scored:
                return (
                    f"Nenhum trecho relevante encontrado para '{query}'. "
                    "Tente termos alternativos ou refine por abordagem clínica."
                )

            scored.sort(key=lambda item: item["score"], reverse=True)
            top = scored[:5]

            lines = [
                f"RESULTADOS DA BUSCA CLÍNICA PARA: '{query}'",
                "------------------------------------------",
            ]
            for idx, item in enumerate(top, start=1):
                lines.append(
                    f"{idx}. [{item['title']}] {item['excerpt']} (Fonte: {item['source']}, score={item['score']})"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Erro ao acessar base de conhecimento: {str(e)}"
