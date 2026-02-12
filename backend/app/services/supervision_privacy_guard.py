import re
from typing import Any, Dict, List

_EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?\d{2})?\s*(?:\(?\d{2}\)?\s*)?(?:9\d{4}|\d{4})[-\s]?\d{4}(?!\d)")
_CPF_PATTERN = re.compile(r"\b\d{3}[.-]?\d{3}[.-]?\d{3}[-]?\d{2}\b")
_CNPJ_PATTERN = re.compile(r"\b\d{2}[.-]?\d{3}[.-]?\d{3}[\/]?\d{4}[-]?\d{2}\b")


def _collect_strings(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        out: List[str] = []
        for item in value:
            out.extend(_collect_strings(item))
        return out
    if isinstance(value, dict):
        out: List[str] = []
        for item in value.values():
            out.extend(_collect_strings(item))
        return out
    return []


def inspect_case_payload(case_payload: Dict[str, Any]) -> Dict[str, Any]:
    texts = _collect_strings(case_payload)
    findings: List[Dict[str, Any]] = []

    for idx, text in enumerate(texts):
        if _EMAIL_PATTERN.search(text):
            findings.append({"type": "email", "index": idx, "sample": _EMAIL_PATTERN.search(text).group(0)})
        if _PHONE_PATTERN.search(text):
            findings.append({"type": "phone", "index": idx, "sample": _PHONE_PATTERN.search(text).group(0)})
        if _CPF_PATTERN.search(text):
            findings.append({"type": "cpf", "index": idx, "sample": _CPF_PATTERN.search(text).group(0)})
        if _CNPJ_PATTERN.search(text):
            findings.append({"type": "cnpj", "index": idx, "sample": _CNPJ_PATTERN.search(text).group(0)})

    finding_types = sorted({str(item.get("type")) for item in findings})

    return {
        "ok": len(findings) == 0,
        "blocked": len(findings) > 0,
        "finding_count": len(findings),
        "finding_types": finding_types,
        "findings": findings[:20],
    }
