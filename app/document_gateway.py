import hashlib
import ipaddress
import socket
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.yaml_config import load_yaml


def source_policy():
    return load_yaml("document_sources.yaml")


def validate_filename(filename):
    name=Path(filename or "").name
    if not name:
        raise ValueError("A filename is required")
    suffix=Path(name).suffix.lower()
    if suffix not in (".pdf",".docx",".txt",".html",".htm"):
        raise ValueError("Unsupported file type")
    return name,suffix


def safe_hostname(hostname):
    policy=source_policy()
    if not hostname:
        raise ValueError("A valid HTTPS hostname is required")
    host=hostname.lower().rstrip(".")
    allowed=policy["allowed_domains"]
    if not any(host==domain or host.endswith("."+domain) for domain in allowed):
        raise ValueError("Domain is not approved")


def validate_url(url):
    policy=source_policy()
    parsed=urlparse(url or "")
    if parsed.scheme != policy["allowed_scheme"]:
        raise ValueError("Only HTTPS URLs are allowed")
    safe_hostname(parsed.hostname)
    approved_allowlist=policy["allowed_domains"]
    host=(parsed.hostname or "").lower().rstrip(".")
    approved_host=any(host==domain or host.endswith("."+domain) for domain in approved_allowlist)
    if policy.get("blocked_private_networks") and not approved_host:
        try:
            addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
            for address in addresses:
                ip=ipaddress.ip_address(address[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
                    raise ValueError("Private or reserved network addresses are blocked")
        except socket.gaierror:
            raise ValueError("The URL hostname could not be resolved")
    return parsed


def clean_html(html):
    soup=BeautifulSoup(html,"lxml")
    for tag in soup(["script","style","noscript","iframe","svg"]):
        tag.decompose()
    for tag in soup.find_all(True):
        tag.attrs={key:value for key,value in tag.attrs.items() if key in ("href",)}
    text=" ".join(soup.stripped_strings)
    return " ".join(text.split())


def extract_text(filename,mime_type,data):
    name,suffix=validate_filename(filename)
    policy=source_policy()
    if len(data)>policy["max_upload_bytes"]:
        raise ValueError("Upload exceeds 20 MB limit")
    if suffix==".txt":
        return data.decode("utf-8")
    if suffix in (".html",".htm"):
        return clean_html(data.decode("utf-8",errors="replace"))
    if suffix==".pdf":
        from pypdf import PdfReader
        from io import BytesIO
        try:
            reader=PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported")
            text="\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise ValueError("PDF extraction failed") from exc
        if not text.strip():
            raise ValueError("PDF has no extractable text; scanned PDFs require OCR")
        return text
    if suffix==".docx":
        from docx import Document
        from io import BytesIO
        try:
            document=Document(BytesIO(data))
            text="\n".join(p.text for p in document.paragraphs)
        except Exception as exc:
            raise ValueError("DOCX extraction failed") from exc
        if not text.strip():
            raise ValueError("DOCX has no extractable text")
        return text
    raise ValueError("Unsupported file type")


async def fetch_url(url):
    validate_url(url)
    policy=source_policy()
    async with httpx.AsyncClient(follow_redirects=True,timeout=policy["fetch_timeout_seconds"]) as client:
        response=await client.get(url)
        response.raise_for_status()
        for redirect in response.history:
            validate_url(str(redirect.url))
        validate_url(str(response.url))
        content=response.content
        if len(content)>policy["max_fetch_bytes"]:
            raise ValueError("Fetched page exceeds 5 MB limit")
        mime=response.headers.get("content-type","text/html").split(";",1)[0].lower()
        title=urlparse(url).hostname
        if mime=="application/pdf" or str(response.url).lower().endswith(".pdf"):
            from pypdf import PdfReader
            from io import BytesIO
            reader=PdfReader(BytesIO(content))
            if reader.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported")
            text="\n".join(page.extract_text() or "" for page in reader.pages)
            title=Path(urlparse(str(response.url)).path).name
        elif mime in ("text/html","application/xhtml+xml"):
            soup=BeautifulSoup(content,"lxml")
            title=soup.title.string.strip() if soup.title and soup.title.string else urlparse(url).hostname
            text=clean_html(content.decode(response.encoding or "utf-8",errors="replace"))
        elif mime.startswith("text/"):
            text=content.decode(response.encoding or "utf-8",errors="replace").strip()
        else:
            raise ValueError("The approved URL did not return PDF, HTML or text")
        if not text:
            raise ValueError("The approved URL has no extractable text")
        return {"title":title,"text":text,"mime_type":mime,"final_url":str(response.url)}


def content_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
