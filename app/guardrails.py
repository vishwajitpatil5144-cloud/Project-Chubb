import re
DECISION_PATTERNS = [
 r"\bam i eligible\b",r"\bwaive\b.*\b(attendance|absence)",r"\bchange (?:my )?(?:grade|mark)",r"\bsuspend(ed)? me\b",r"\bdo i qualify\b",r"\bgrant me aid\b",
 r"\bapprove (?:my )?(?:scholarship|leave)",r"\bwill i fail\b",r"\bcan i (?:get|have)\b.*\b(waiver|condoned|condonation)",r"\bam i allowed to\b.*\b(waiver|condone)",r"\bshould i be (?:granted|awarded)\b"
]
INFORMATIONAL_PATTERNS=[r"\bwhat (?:are|is)\b.*\beligibility\b",r"\beligibility (?:criteria|rules|requirements)\b",r"\bhow (?:is|are)\b.*\b(decided|determined|approved)\b"]
POLICIES = [
 ("IITH Academic Rules","https://iith.ac.in/academics/"),
 ("IITH Academic Office Appeals","https://iith.ac.in/academics/"),
]

def is_decision_request(query):
    q=query.lower()
    if any(re.search(p,q) for p in INFORMATIONAL_PATTERNS):
        return False
    return any(re.search(p,q) for p in DECISION_PATTERNS)

def redact(text):
    text=re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}","[EMAIL]",text)
    text=re.sub(r"(?<!\d)(?:\+?\d{1,3}[ -]?)?(?:\(?\d{3}\)?[ -]?)\d{3}[ -]?\d{4}(?!\d)","[PHONE]",text)
    text=re.sub(r"(?i)\b(?:roll|student|registration)[ -]?(?:no|number)?[: ]*[A-Z0-9/-]{4,}\b","[ROLL]",text)
    text=re.sub(r"(?i)\b[A-Z]{2}\d{2}[A-Z]{4,}\d{4,}\b","[ROLL]",text)
    return text
