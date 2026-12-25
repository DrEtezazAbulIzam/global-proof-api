import io
import zipfile

import pytest

from app import convert
from tests.test_api import auth, c, signup  # noqa: F401

DOCUMENT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Introduction</w:t></w:r></w:p>
<w:p><w:r><w:t>This paper discuses the recieved results of the study.</w:t></w:r></w:p>
</w:body></w:document>"""
TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def make_docx() -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", DOCUMENT)
    return b.getvalue()


def test_kind_of():
    assert convert.kind_of(make_docx()) == "docx"
    assert convert.kind_of(convert.OLE2 + b"\0" * 100) == "doc"
    assert convert.kind_of(b"%PDF-1.4 x") is None
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("a.txt", "x")
    assert convert.kind_of(b.getvalue()) is None           # a zip, but not a Word document
    assert convert.kind_of(b"PK\x03\x04broken") is None


def test_auth_and_rejections(c):
    assert c.post("/convert/pdf", content=make_docx()).status_code == 401
    tok = signup(c, "convert@example.com")
    assert c.post("/convert/pdf", content=b"", headers=auth(tok)).status_code == 400
    r = c.post("/convert/pdf", content=b"%PDF-1.4 not word", headers=auth(tok))
    assert r.status_code == 415 and r.json()["detail"] == "not_word"
    # an OLE2 file that is not a Word document: LibreOffice gives no PDF
    if convert.available():
        r = c.post("/convert/pdf", content=convert.OLE2 + b"\0" * 600, headers=auth(tok))
        assert r.status_code == 422 and r.json()["detail"] == "convert_failed"


def test_too_large(c, monkeypatch):
    tok = signup(c, "convert-big@example.com")
    monkeypatch.setattr(convert.settings, "check_max_mb", 0)
    assert c.post("/convert/pdf", content=make_docx(), headers=auth(tok)).status_code == 413


@pytest.mark.skipif(not convert.available(), reason="LibreOffice is not installed")
def test_docx_to_pdf(c):
    tok = signup(c, "convert-ok@example.com")
    r = c.post("/convert/pdf", content=make_docx(), headers=auth(tok))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert c.get("/convert/health").json() == {"available": True}
