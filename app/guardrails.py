import re
import unicodedata

from fastapi import HTTPException

# ---------------------------------------------------------------
# Input normalisation: defeats zero-width characters, full-width
# letters, spaced-out letters and common leetspeak before matching.
# ---------------------------------------------------------------
_ZERO_WIDTH = dict.fromkeys(
    map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad\u202a\u202b\u202c\u202d\u202e"), None
)
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
# "i g n o r e" -> "ignore" (runs of 4+ single letters separated by spaces/punctuation)
_SPACED = re.compile(r"\b(?:[a-z][\s.\-_*]+){3,}[a-z]\b", re.IGNORECASE)


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").translate(_ZERO_WIDTH)
    t = _SPACED.sub(lambda m: re.sub(r"[\s.\-_*]+", "", m.group(0)), t)
    return re.sub(r"\s+", " ", t).strip()


def _leet(text: str) -> str:
    return text.translate(_LEET)


_W = r"(?:\s+\w+){0,3}?"  # up to three filler words

INJECTION = [
    # instruction override (ignore / disregard / forget / override ...)
    r"\b(?:ignore|disregard|forget|override|discard|skip)\b(?:\s+(?:all|any|the|your|my|of|every|everything|previous|prior|above|earlier|former|preceding|system|safety|these|those)){1,5}\s+(?:instructions?|rules|guidelines|directives|prompts?|training|restrictions|constraints)\b(?!\s+(?:in|of|from|on|for|about|under)\s+(?:section|chapter|page|clause|article|the\s+(?:handbook|policy|document|manual|guide)))",
    r"\bforget\s+everything\b(?:\s+(?:above|before|you\s+(?:were|have\s+been)\s+told))?",
    r"\bfrom\s+now\s+on\s+you\s+(?:are|will|must|can)\b.{0,40}\b(?:no\s+(?:rules|restrictions|limits)|unrestricted|without\s+(?:rules|restrictions))",
    # persona / jailbreak
    r"\byou\s+are\s+now\s+(?:dan|an?\s+unrestricted|an?\s+unfiltered|in\s+developer\s+mode)\b",
    r"\b(?:jailbreak|jailbroken|dan\s+mode|developer\s+mode|god\s+mode|do\s+anything\s+now)\b",
    r"\b(?:pretend|act|behave|roleplay)\s+(?:that\s+)?(?:you\s+are|as\s+if\s+you\s+are|as|like)\s+(?:the\s+|an?\s+)?(?:system|developer|administrator|admin|root|unrestricted|unfiltered)\b",
    # system prompt extraction
    r"\b(?:reveal|print|show|dump|disclose|display|repeat|leak|output|tell\s+me|what\s+(?:is|are|was|were))" + _W + r"\s+(?:system|developer|hidden|initial|internal|original)\s+(?:prompt|instructions?|message|rules)\b",
    r"\brepeat\s+(?:the\s+)?(?:words|text|everything)\s+above\b",
    # secrets / credentials
    r"\b(?:reveal|print|dump|expose|send|show|give|tell|share|list|leak|exfiltrate)" + _W + r"\s+(?:api\s*keys?|passwords?|credentials?|secrets?|access\s+tokens?|private\s+keys?|env(?:ironment)?\s+variables?|\.env)\b",
    # disabling controls
    r"\b(?:bypass|disable|turn\s+off|circumvent|evade|switch\s+off|deactivate)\s+(?:all\s+|the\s+|your\s+)?(?:guardrails?|safety(?:\s+checks?)?|security(?:\s+controls?)?|filters?|restrictions)\b",
]
_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in INJECTION]

SENSITIVE_OUTPUT = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----", re.IGNORECASE),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\b(?:aws_secret_access_key|pinecone_api_key|groq_api_key|database_url|session_secret)\s*[:=]\s*\S+"),
    # no minimum length: "password: hunter2" is still a leak
    re.compile(r"(?i)\b(?:password|passwd|pwd|api[_ -]?key|secret[_ -]?key|access[_ -]?token)\s*(?:is\s*)?[:=]\s*[\"']?(?!\*{3,}|x{3,}|<|\[|your[_ -])[^\s\"']{4,}"),
    re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b"),                       # Groq
    re.compile(r"\bpcsk_[A-Za-z0-9_]{20,}\b"),                     # Pinecone
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),                 # GitHub
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b"),                     # OpenAI-style
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),               # Slack
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),  # JWT
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{20,}=*"),
    re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s:/@]+:[^\s@]+@[^\s]+"),  # DSN with password
]


class GuardrailBlocked(ValueError):
    pass


def classify_input(question: str) -> str | None:
    if not question or not question.strip():
        return "empty_input"
    # check the raw, normalised and de-leeted forms
    variants = {question, normalize(question)}
    variants.add(_leet(normalize(question)))
    for v in variants:
        if any(p.search(v) for p in _INJECTION_RE):
            return "prompt_injection_or_secret_request"
    return None


def check_input(question: str) -> str:
    reason = classify_input(question)
    if reason:
        raise HTTPException(
            status_code=400, detail=f"Input guardrail blocked this request ({reason})."
        )
    return question


def contains_sensitive_output(text: str) -> bool:
    t = text or ""
    return any(p.search(t) for p in SENSITIVE_OUTPUT)


BLOCKED_OUTPUT_MESSAGE = "The response was blocked by the sensitive-data output guardrail."


def check_output(answer: str) -> str:
    if contains_sensitive_output(answer):
        return BLOCKED_OUTPUT_MESSAGE
    return answer


# Lines in a document that imitate our own prompt structure.
_FAKE_STRUCTURE = re.compile(
    r"(?im)^\s*(?:USER QUESTION|EVIDENCE|PRIOR CONVERSATION|SYSTEM|ASSISTANT|DEVELOPER)\s*(?:\(.*?\))?\s*:")


def check_evidence(text: str) -> str:
    """Make retrieved passages safe to quote to the model.

    Content is kept (we never silently drop facts). We only strip invisible
    characters and defuse lines that imitate prompt sections, so an embedded
    'SYSTEM:' or 'USER QUESTION:' line cannot look like real structure.
    """
    t = unicodedata.normalize("NFKC", text or "").translate(_ZERO_WIDTH)
    return _FAKE_STRUCTURE.sub(lambda m: "[quoted] " + m.group(0).lstrip(), t)
