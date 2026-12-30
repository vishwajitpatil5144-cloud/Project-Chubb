import re
DECISION_PATTERNS = [
 r"\bam i eligible\b",r"\bwaive\b.*\b(attendance|absence)",r"\bchange (?:my )?(?:grade|mark)",r"\bsuspend(ed)? me\b",r"\bdo i qualify\b",r"\bgrant me aid\b",
 r"\bapprove (?:my )?(?:scholarship|leave)",r"\bwill i fail\b"
]
POLICIES = [
 ("Decision Policy","https://example.edu/policies/decision-policy"),
 ("Student Appeals","https://example.edu/policies/appeals"),
]

def is_decision_request(query):
    q=query.lower()
    return any(re.search(p,q) for p in DECISION_PATTERNS)

def redact(text):
    text=re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}","[EMAIL]",text)
    text=re.sub(r"(?<!\d)(?:\+?\d{1,3}[ -]?)?(?:\(?\d{3}\)?[ -]?)\d{3}[ -]?\d{4}(?!\d)","[PHONE]",text)
    text=re.sub(r"(?i)\b(?:roll|student|registration)[ -]?(?:no|number)?[: ]*[A-Z0-9/-]{4,}\b","[ROLL]",text)
    return text
