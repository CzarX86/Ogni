import json
from typing import Optional
from app.services.firebase import firebase_service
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

            docs = []
            for collection_name in ("clinical_knowledge_docs", "clinical_docs"):
                query_ref = (
                    firebase_service.db.collection(collection_name)
                    .where("psychologist_id", "==", self.tenant_id)
                    .limit(200)
                )
                docs.extend(list(query_ref.stream()))
                if docs:
                    break

            if not docs:
                return (
                    "Nenhum documento clínico indexado para este consultório ainda. "
                    "Importe materiais técnicos para habilitar respostas com base documental."
                )

            scored = []
            for doc in docs:
                data = doc.to_dict() or {}
                title = str(data.get("title") or data.get("name") or "Documento sem título")
                content = str(data.get("content") or data.get("text") or "")
                source = str(data.get("source") or data.get("file_name") or doc.id)
                tags = data.get("tags") or []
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
