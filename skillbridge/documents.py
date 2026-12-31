"""In-memory extraction for personal documents. No file paths from clients."""
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import ZipFile

LIMIT = 3 * 1024 * 1024


def extract(ext, raw):
    if not raw or len(raw) > LIMIT:
        raise ValueError("Choose a nonempty file up to 3 MB.")
    if ext not in {"pdf", "docx", "txt", "md"}:
        raise ValueError("Choose PDF, DOCX, Markdown or plain text.")
    try:
        if ext == "pdf":
            from pypdf import PdfReader
            pdf = PdfReader(BytesIO(raw))
            if pdf.is_encrypted or len(pdf.pages) > 12:
                raise ValueError()
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        elif ext == "docx":
            with ZipFile(BytesIO(raw)) as doc:
                member = doc.getinfo("word/document.xml")
                if member.file_size > 5_000_000:
                    raise ValueError()
                xml = doc.read(member)
                if b"<!DOCTYPE" in xml.upper():
                    raise ValueError()
                root = ET.fromstring(xml)
                text = "\n".join("".join(t.text or "" for t in p.findall(".//{*}t"))
                                 for p in root.findall(".//{*}p"))
        else:
            text = raw.decode("utf-8-sig")
    except ImportError as exc:
        raise ValueError("PDF support needs pypdf. See README for installation, or paste the text.") from exc
    except Exception as exc:
        raise ValueError("Could not read this file. Try an unlocked document of 12 pages or less, or paste text.") from exc
    text = text.strip()
    if not text or "\0" in text:
        raise ValueError("No readable text found. For scans, use OCR first or paste the text.")
    if len(text) > 40000:
        raise ValueError("Reduce your résumé to 40,000 characters or less.")
    return text
