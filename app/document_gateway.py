import hashlib
import html
import ipaddress
import re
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
    if host=="sites.google.com":
        if not parsed.path.startswith("/iith.ac.in/"):
            raise ValueError("Google Sites pages are restricted to the IITH path")
    return parsed


def clean_html(raw_html):
    soup=BeautifulSoup(raw_html,"lxml")
    for tag in soup(["script","style","noscript","iframe","svg","nav","header","footer","aside","form"]):
        tag.decompose()

    counters=[]
    for counter in soup.select("[data-to]"):
        value=counter.get("data-to")
        parent=counter.parent
        label=""
        if parent:
            sibling=parent.find(["span","small"])
            if sibling:
                label=sibling.get_text(" ",strip=True)
        if value:
            counters.append(f"{label}: {value}" if label else value)

    root=soup.find("main") or soup.find("article") or soup
    seen=set()
    lines=[]
    for line in root.stripped_strings:
        line=" ".join(line.split())
        if len(line)>2 and line not in seen:
            seen.add(line)
            lines.append(line)
    if counters:
        lines.extend(counters)
    return "\n".join(lines)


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
        try:
            return extract_pdf(data)
        except Exception as exc:
            if isinstance(exc,ValueError):
                raise
            raise ValueError("PDF extraction failed") from exc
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


def extract_pdf(data):
    import pdfplumber
    from io import BytesIO
    sections=[]
    with pdfplumber.open(BytesIO(data)) as pdf:
        for page_number,page in enumerate(pdf.pages,start=1):
            page_lines=[]
            page_text=page.extract_text() or ""
            if page_text.strip():
                page_lines.append(page_text.strip())
            for table in page.extract_tables() or []:
                if not table:
                    continue
                rows=[]
                for row in table:
                    values=[str(value).strip() if value is not None else "" for value in row]
                    if any(values):
                        rows.append(" | ".join(values))
                if rows:
                    page_lines.append("TABLE\n"+"\n".join(rows))
            if page_lines:
                sections.append(f"Page {page_number}\n"+"\n".join(page_lines))
    text="\n\n".join(sections)
    if not text.strip():
        raise ValueError("PDF has no extractable text; scanned PDFs require OCR")
    return text


async def fetch_url(url):
    validate_url(url)
    policy=source_policy()
    async with httpx.AsyncClient(follow_redirects=False,timeout=policy["fetch_timeout_seconds"]) as client:
        response=await client.get(url)
        redirect_count=0
        while response.status_code in (301,302,303,307,308):
            redirect_count+=1
            if redirect_count>5:
                raise ValueError("Too many redirects")
            destination=response.headers.get("location")
            if not destination:
                raise ValueError("Redirect has no destination")
            from urllib.parse import urljoin
            destination=urljoin(str(response.url),destination)
            validate_url(destination)
            response=await client.get(destination)
        response.raise_for_status()
        content=response.content
        if len(content)>policy["max_fetch_bytes"]:
            raise ValueError("Fetched page exceeds 5 MB limit")
        mime=response.headers.get("content-type","text/html").split(";",1)[0].lower()
        title=urlparse(url).hostname
        if mime=="application/pdf" or str(response.url).lower().endswith(".pdf"):
            try:
                text=extract_pdf(content)
            except Exception as exc:
                if isinstance(exc,ValueError):
                    raise
                raise ValueError("PDF extraction failed") from exc
            title=Path(urlparse(str(response.url)).path).name
        elif mime in ("text/html","application/xhtml+xml"):
            decoded=content.decode(response.encoding or "utf-8",errors="replace")
            soup=BeautifulSoup(content,"lxml")
            title=soup.title.string.strip() if soup.title and soup.title.string else urlparse(url).hostname
            if str(response.url).lower().endswith("/bus_schedule/") or "bus_schedule" in str(response.url).lower():
                sheet_url=find_published_sheet(decoded)
                if sheet_url:
                    validate_url(sheet_url)
                    if not PUBLISHED_SHEET_PATTERN.match(sheet_url):
                        raise ValueError("Only the published IITH bus Sheet may be followed")
                    csv_url=sheet_url.split("/pubhtml",1)[0]+"/pub?output=csv"
                    validate_url(csv_url)
                    sheet_response=await client.get(csv_url)
                    sheet_redirect_count=0
                    while sheet_response.status_code in (301,302,303,307,308):
                        sheet_redirect_count+=1
                        if sheet_redirect_count>5:
                            raise ValueError("Too many redirects")
                        destination=sheet_response.headers.get("location")
                        if not destination:
                            raise ValueError("Redirect has no destination")
                        from urllib.parse import urljoin
                        destination=urljoin(str(sheet_response.url),destination)
                        validate_url(destination)
                        sheet_response=await client.get(destination)
                    sheet_response.raise_for_status()
                    validate_url(str(sheet_response.url))
                    text=sheet_response.text if "text/csv" in sheet_response.headers.get("content-type","") else extract_published_sheet(sheet_response.text)
                    title="IITH Bus Schedule"
                    mime="text/csv"
                else:
                    text=clean_html(decoded)
            else:
                text=clean_html(decoded)
        elif mime.startswith("text/"):
            text=content.decode(response.encoding or "utf-8",errors="replace").strip()
        else:
            raise ValueError("The approved URL did not return PDF, HTML or text")
        if not text:
            raise ValueError("The approved URL has no extractable text")
        return {"title":title,"text":text,"mime_type":mime,"final_url":str(response.url)}


def content_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


PUBLISHED_SHEET_PATTERN=re.compile(r"^https://docs\.google\.com/spreadsheets/d/e/2PACX-[^/?]+/pubhtml(?:\?.*)?$",re.I)

def extract_published_sheet(raw_html):
    soup=BeautifulSoup(raw_html,"lxml")
    rows=[]
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            values=[" ".join(td.get_text(" ",strip=True).split()) for td in tr.find_all(["td","th"])]
            if any(values):
                rows.append(" | ".join(values))
    if not rows:
        return clean_html(raw_html)
    return "\n".join(rows)

def find_published_sheet(raw_html):
    matches=re.findall(r"https://docs\.google\.com/spreadsheets/d/e/2PACX-[^\"'<>\s]+",html.unescape(raw_html))
    for match in matches:
        match=html.unescape(match).replace("&amp;","&")
        if PUBLISHED_SHEET_PATTERN.match(match):
            return match
    return None
