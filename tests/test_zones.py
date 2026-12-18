from app import zones
from tests.test_api import auth, c, signup  # noqa: F401

# a small TEI in GROBID's shape (header author with affiliation, abstract and body paragraphs, a figure, a reference)
TEI = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><sourceDesc><biblStruct coords="1,40.0,90.0,500.0,60.0">
<analytic><author><persName coords="1,40.0,100.0,120.0,10.0"><forename>Ola</forename><surname>Hamdan</surname></persName>
<affiliation coords="1,40.0,112.0,400.0,20.0"><orgName>University of Aleppo</orgName></affiliation></author></analytic>
</biblStruct></sourceDesc></fileDesc><profileDesc><abstract><div><p coords="1,40.0,200.0,500.0,40.0">Although the antomy is known.</p></div></abstract></profileDesc></teiHeader>
<text><body><div><head coords="2,40.0,60.0,200.0,12.0">Methods</head><p coords="2,40.0,80.0,240.0,300.0;2,300.0,80.0,240.0,120.0">Text <ref coords="2,90.0,80.0,12.0,9.0">[1]</ref>.</p>
<figure coords="3,40.0,400.0,500.0,60.0"><head>Fig. 1</head><figDesc>A Exposed muscle</figDesc></figure></div></body>
<back><div><listBibl><biblStruct coords="7,300.0,100.0,240.0,30.0"/></listBibl></div></back></text></TEI>"""


def test_parse_prose_and_skips():
    z = zones.parse(TEI)
    assert {"page": 1, "x": 40.0, "y": 200.0, "w": 500.0, "h": 40.0} in z["prose"]
    assert len([b for b in z["prose"] if b["page"] == 2]) == 2          # a paragraph over two columns
    kinds = {(b["page"], b["y"]) for b in z["skip"]}
    assert (1, 100.0) in kinds and (1, 112.0) in kinds                  # author, affiliation
    assert (3, 400.0) in kinds and (7, 100.0) in kinds and (2, 80.0) in kinds   # figure, reference, citation callout


def test_zones_endpoint(c, monkeypatch):
    tok = signup(c, "zones@example.com")
    assert c.post("/zones", content=b"%PDF-1.4 x").status_code == 401
    assert c.post("/zones", content=b"not a pdf", headers=auth(tok)).status_code == 400
    monkeypatch.setattr(zones, "grobid", lambda pdf: TEI)
    r = c.post("/zones", content=b"%PDF-1.4 x", headers=auth(tok)).json()
    assert r["prose"] and r["skip"]

    def down(pdf):
        raise OSError("no grobid")
    monkeypatch.setattr(zones, "grobid", down)
    assert c.post("/zones", content=b"%PDF-1.4 x", headers=auth(tok)).status_code == 503
