from app import rules
from tests.test_api import auth, c, signup  # noqa: F401 (c: the client fixture)


def test_rules_check_chunks_and_offsets(c, monkeypatch):
    seen = []

    def fake(piece, lang):
        seen.append((len(piece), lang))
        k = piece.find("an book")
        return [{"offset": k, "length": 7, "replacements": [{"value": "a book"}], "message": "Use a",
                 "rule": {"id": "EN_A_VS_AN", "category": {"id": "GRAMMAR"}, "issueType": "grammar"}}] if k >= 0 else []
    monkeypatch.setattr(rules, "_call", fake)
    tok = signup(c, "rules@example.com")
    text = ("This is fine text. " * 1500) + "\n\nHe read an book."
    r = c.post("/rules/check", json={"text": text, "dialect": "uk"}, headers=auth(tok))
    assert r.status_code == 200
    m = r.json()["matches"]
    assert len(m) == 1 and text[m[0]["offset"]:m[0]["offset"] + 7] == "an book" and m[0]["replacements"] == ["a book"]
    assert len(seen) >= 2 and all(lang == "en-GB" for _, lang in seen)
    assert c.post("/rules/check", json={"text": "x"}).status_code == 401


def test_rules_unavailable(c, monkeypatch):
    def down(piece, lang):
        raise OSError("down")
    monkeypatch.setattr(rules, "_call", down)
    tok = signup(c, "rules2@example.com")
    assert c.post("/rules/check", json={"text": "Hello."}, headers=auth(tok)).status_code == 503
