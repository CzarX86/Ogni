"""Chat Shared Utilities Module"""
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

# Crisis detection patterns
CRISIS_PATTERNS = [
    {"tag": "suicidio_direto", "pattern": r"\b(quero morrer|vou me matar|pensando em morrer)\b", "weight": 5},
    {"tag": "suicidio_indireto", "pattern": r"\b(suicidio|suicídio|morrer|fim da vida)\b", "weight": 3},
    {"tag": "autoagressao", "pattern": r"\b(autoagress|auto agress|me cortar|machucar)\b", "weight": 4},
    {"tag": "violencia", "pattern": r"\b(homicidio|homicídio|matar alguém)\b", "weight": 4},
]


def detect_crisis(message: str) -> Dict[str, Any]:
    """Detect crisis indicators in message."""
    detected = []
    total_score = 0
    
    for pattern_info in CRISIS_PATTERNS:
        matches = re.findall(pattern_info["pattern"], message, re.IGNORECASE)
        if matches:
            detected.append({
                "tag": pattern_info["tag"],
                "count": len(matches),
                "weight": pattern_info["weight"],
            })
            total_score += pattern_info["weight"] * len(matches)
    
    severity = "none"
    if total_score >= 6:
        severity = "high"
    elif total_score >= 3:
        severity = "medium"
    elif total_score >= 1:
        severity = "low"
    
    return {
        "detected": len(detected) > 0,
        "severity": severity,
        "score": total_score,
        "patterns": detected,
    }


def _normalize_text(text: str) -> str:
    """Normalize text for processing."""
    if not text:
        return ""
    return text.strip().lower()


def _safe_excerpt(text: str, max_length: int = 100) -> str:
    """Create safe text excerpt."""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
