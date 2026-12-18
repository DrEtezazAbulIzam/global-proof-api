"""Contextual grammar (level 2), levels 3 (stylistic editing) and 4 (structural editing) with the server's own model.

The model runs locally (llama.cpp server, OpenAI-compatible API); no text leaves the server.
The model is asked for JSON that follows a schema, and every answer is checked: a stylistic
issue is kept only if the text it quotes really is in the paragraph, so the app can underline it.
"""
from __future__ import annotations

import difflib
import json
import re
import urllib.request

from .config import settings

LANG_NAME = {"ar": "Arabic", "en": "English", "tr": "Turkish"}
DIALECT_NAME = {"us": "American", "uk": "British", "ca": "Canadian", "au": "Australian"}

STYLE_KINDS = ["wordy", "unclear", "passive", "register", "repetition", "flow"]
STRUCTURE_KINDS = ["order", "transition", "paragraph_length", "heading", "redundant", "missing"]

# errors that need the meaning of the text: what the on-device checker cannot see
GRAMMAR_KINDS = ["tense", "agreement", "number", "prepositions", "articles", "pronouns", "punctuation", "word-choice"]

GRAMMAR_SCHEMA = {
    "type": "object",
    "properties": {"errors": {"type": "array", "maxItems": 6, "items": {
        "type": "object",
        "properties": {
            "original": {"type": "string"},
            "correction": {"type": "string"},
            "kind": {"type": "string", "enum": GRAMMAR_KINDS},
        },
        "required": ["original", "correction", "kind"],
    }}},
    "required": ["errors"],
}

CLARITY_SCHEMA = {
    "type": "object",
    "properties": {"flags": {"type": "array", "maxItems": 8, "items": {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            "original": {"type": "string"},
            "suggestion": {"type": "string"},
            "explanation": {"type": "string"},
        },
        "required": ["n", "original", "suggestion", "explanation"],
    }}},
    "required": ["flags"],
}
CLARITY_BATCH = 4


def clarity_prompt(paragraphs: list[str], lang: str, dialect: str) -> list[dict]:
    numbered = "\n\n".join(f"[{i + 1}] {p[:1500]}" for i, p in enumerate(paragraphs))
    return [
        {"role": "system", "content": (
            "You are a senior English copy editor doing a MEDIUM edit (Einsohn; Editors Canada): the spelling and grammar "
            f"are already corrected. The text is {DIALECT_NAME.get(dialect, 'American')} English, from an academic paper. "
            "Point out ONLY sentences that are ambiguous (can be read two ways), so awkward that a reader must read them "
            "twice, or that still have a grammar or wording error. Most paragraphs have none: return an empty list for them. "
            "Never flag a sentence only to rephrase it, never flag names, numbers, references, headings or figure captions. "
            "At most two flags per paragraph. 'n' is the paragraph number; 'original' is copied EXACTLY from it and is the "
            "WHOLE sentence (an abbreviation such as Fig., et al., e.g., i.e. does not end a sentence); 'suggestion' is the "
            "same sentence with the smallest change that fixes it: keep the author's words and meaning, never add facts, "
            "numbers, figures or references that are not in the original; "
            f"'explanation' is one short sentence in {LANG_NAME.get(lang, 'English')} saying why it is unclear. JSON only."
        )},
        {"role": "user", "content": numbered},
    ]


CAPTION = re.compile(r"\(colou?r figure online\)|^\s*(fig\.?|figure|table)\s*\d", re.I)
_ABBR = re.compile(r"(?:\b(?:Fig|Figs|Eq|Ref|Refs|No|Vol|pp?|vs|ca|approx|al|e\.g|i\.e|ie|cf|Dr|Mr|Mrs|Ms|Prof|St)\.)\s*$", re.I)


def _whole_sentence(text: str, i: int, orig: str, sug: str) -> str:
    """The model sometimes stops at an abbreviation ("as seen in Fig."): the span runs on to the sentence's real end
    when the suggestion goes on past it (its last word is in the text that follows)."""
    end = i + len(orig)
    if not _ABBR.search(text[i:end]) and orig.rstrip()[-1:] in ".!?":
        return orig
    rest = text[end:end + 400]
    for m in re.finditer(r"[.!?](?=\s+[A-Z(\[]|\s*$)", rest):
        if _ABBR.search(text[i:end + m.end()]):
            continue
        last = re.findall(r"[A-Za-z0-9]+", sug)[-1:]
        if last and re.search(rf"\b{re.escape(last[0])}\b", rest[:m.end()], re.I):
            return text[i:end + m.end()]
        break
    return orig


_NOT_PROSE = re.compile(r"\b(disclosures?|conflicts? of interest|funding|acknowledg(e)?ments?|author contributions|ethic(s|al) approval|"
                        r"informed consent|data availability|competing interests|corresponding author)\b", re.I)
_MODALS = ("is", "are", "was", "were", "be", "may", "might", "can", "could", "must", "should", "shall", "will", "would",
           "not", "no", "never", "cannot", "only", "always")


_FUNCTION_WORDS = {"that", "which", "this", "these", "those", "with", "from", "into", "onto", "upon", "than", "then",
                   "also", "very", "such", "were", "have", "been", "being", "there", "their", "they", "them", "what",
                   "when", "where", "while", "whom", "whose", "about", "order", "thus", "hence", "however", "therefore",
                   "both", "either", "neither", "each", "some", "more", "most", "only", "just", "even", "much", "many",
                   "does", "done", "made", "make", "will", "would", "could", "should", "might", "must", "shall"}
_MEDICAL = re.compile(r"(ectomy|otomy|ostomy|plasty|pexy|iasis|itis|osis|emia|aemia|algia|pathy|scopy|scopic|oma|"
                      r"plegia|rrhaphy|rrhea|rrhoea|uria|cele|stasis|genesis|trophy|megaly)$")


def _sentences(t: str) -> list[str]:
    """Sentences of a text; an abbreviation (Fig., et al., e.g.) does not end one."""
    out, cur = [], 0
    for m in re.finditer(r"[.!?](?=\s+[A-Z(\[]|\s*$)", t):
        if _ABBR.search(t[cur:m.end()]):
            continue
        out.append(t[cur:m.end()].strip())
        cur = m.end()
    if t[cur:].strip():
        out.append(t[cur:].strip())
    return out


def _safe_suggestion(orig: str, sug: str) -> str | None:
    """The suggestion, cut to the sentences it replaces, or None when it would change the meaning."""
    so, ss = _sentences(orig), _sentences(sug)
    # the model sometimes runs on into the next sentence: the extra sentences go (they would be doubled)
    if len(ss) > max(1, len(so)):
        sug = " ".join(ss[:max(1, len(so))])
    if sug.strip(". ") == orig.strip(". "):
        return None
    words = lambda t: re.findall(r"[a-z']+", t.lower())
    wo, ws = words(orig), words(sug)
    # how sure the sentence is (is required → may be required), and negation, never change
    if any(wo.count(m) != ws.count(m) for m in _MODALS if m not in ("is", "are", "was", "were", "be")) or \
            (("may" in ws or "might" in ws or "can" in ws) and wo.count("is") + wo.count("are") > ws.count("is") + ws.count("are")):
        return None
    # nothing the author said is dropped: a word with meaning (an operation, a disease, a measure) may be reworded
    # but not deleted ("ventral hernia repair, appendectomy, and antireflux surgery" → without appendectomy)
    import difflib
    # (a misplaced adverb or participle may go: "we described detailed the rules", "has dramatically increased")
    content = lambda w: len(w) >= 4 and w not in _FUNCTION_WORDS and not re.search(r"(ly|ed)$", w)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wo, ws, autojunk=False).get_opcodes():
        if op in ("delete", "replace") and sum(map(content, wo[i1:i2])) > sum(map(content, ws[j1:j2])):
            return None
    # medical terms stay as the author wrote them (cholelithiasis is not "gallstones")
    if any(_MEDICAL.search(w) and w not in ws for w in wo):
        return None
    # "significant" means a statistical result in a paper: never brought in
    if any(w.startswith("significant") for w in ws) and not any(w.startswith("significant") for w in wo):
        return None
    # never anything the author did not write: numbers, figures, references
    if set(re.findall(r"\d+(?:\.\d+)?", sug)) - set(re.findall(r"\d+(?:\.\d+)?", orig)):
        return None
    return sug


def check_clarity(paragraphs: list[dict], lang: str, dialect: str) -> list[dict]:
    """Medium edit: ambiguous or awkward sentences in a few paragraphs, as suggestions (the author decides)."""
    ans = chat(clarity_prompt([p["text"] for p in paragraphs], lang, dialect), CLARITY_SCHEMA, max_tokens=900)
    out = []
    for it in ans.get("flags") or []:
        k = int(it.get("n", 0) or 0) - 1
        if not 0 <= k < len(paragraphs):
            continue
        p = paragraphs[k]
        orig, sug = str(it.get("original", "")), str(it.get("suggestion", "")).strip()
        i = _find(p["text"], orig)
        if i < 0 or not sug or sug.strip('. ') == orig.strip().strip('. '):
            continue
        orig = p["text"][i:i + len(orig.strip().strip('"“”'))]
        if CAPTION.search(orig):
            continue  # a figure caption, not prose
        orig = _whole_sentence(p["text"], i, orig, sug)
        # a piece of a sentence (cut at the end of a column or a page, "Unlike laparoscopic cholecystec-"):
        # the rest of it is elsewhere, so nothing is suggested
        cut_off = p["text"].rstrip().endswith(orig.strip()) and not re.search(r"[.!?:][\"'”’)\]]*$", orig.strip())
        if cut_off or orig.strip().endswith("-"):
            continue
        # disclosures, funding, acknowledgements: names and formal statements, not prose to edit
        if _NOT_PROSE.search(orig) or _NOT_PROSE.search(p["text"][:120]):
            continue
        sug = _safe_suggestion(orig, sug)
        if sug is None:
            continue
        out.append({"paragraph": p["id"], "start": i, "end": i + len(orig), "level": 2, "kind": "clarity",
                    "problem": orig, "suggestion": sug, "note": str(it.get("explanation", ""))[:300]})
    return out


STYLE_SCHEMA = {
    "type": "object",
    "properties": {"issues": {"type": "array", "maxItems": 3, "items": {
        "type": "object",
        "properties": {
            "original": {"type": "string"},
            "rewrite": {"type": "string"},
            "kind": {"type": "string", "enum": STYLE_KINDS},
            "explanation": {"type": "string"},
        },
        "required": ["original", "rewrite", "kind", "explanation"],
    }}},
    "required": ["issues"],
}

STRUCTURE_SCHEMA = {
    "type": "object",
    "properties": {"issues": {"type": "array", "maxItems": 8, "items": {
        "type": "object",
        "properties": {
            "paragraph": {"type": "integer"},
            "kind": {"type": "string", "enum": STRUCTURE_KINDS},
            "note": {"type": "string"},
        },
        "required": ["paragraph", "kind", "note"],
    }}},
    "required": ["issues"],
}


def grammar_prompt(paragraph: str, dialect: str, context: str = "") -> list[dict]:
    ctx = f"Context (the paragraph before; do not check it): {context[-600:]}\n\n" if context else ""
    return [
        {"role": "system", "content": (
            "You are a meticulous English proofreader. "
            f"The text is in {DIALECT_NAME.get(dialect, 'American')} English. "
            "Find only clear grammatical errors that need the meaning of the text to see: a verb tense that does not fit "
            "the time of the events (e.g. a past narrative), subject-verb agreement, a noun that should be singular or plural, "
            "a wrong preposition, a wrong or missing article, a wrong pronoun, a wrong word, or a question that ends with a full stop. "
            "Do NOT report spelling, capital letters, spacing, style or wording preferences. Do not rewrite sentences. "
            "If there is no clear error, return an empty list. "
            "'original' must be copied EXACTLY from the paragraph: the smallest phrase (one to four words) that contains the error. "
            "'correction' is the corrected version of exactly that phrase. Answer with JSON only."
        )},
        {"role": "user", "content": ctx + "Paragraph to check:\n" + paragraph},
    ]


def style_prompt(paragraph: str, lang: str, dialect: str) -> list[dict]:
    return [
        {"role": "system", "content": (
            "You are a senior English stylistic editor (Editors Canada, level 3: stylistic editing). "
            f"The text is in {DIALECT_NAME.get(dialect, 'American')} English. "
            "Find at most 3 places where the paragraph would read clearly better: wordiness, unclear or ambiguous "
            "phrasing, needless passive voice, wrong register, repetition, or poor flow. "
            "Do NOT report spelling, grammar or punctuation mistakes; they are handled elsewhere. "
            "If the paragraph is already good, return an empty list. "
            "'original' must be copied EXACTLY from the paragraph (a phrase or one sentence). "
            "'rewrite' is your improved English version of exactly that part. "
            f"'explanation' is one short sentence in {LANG_NAME.get(lang, 'English')}. Answer with JSON only."
        )},
        {"role": "user", "content": paragraph},
    ]


def structure_prompt(paragraphs: list[str], lang: str) -> list[dict]:
    numbered = "\n\n".join(f"[{i + 1}] {p[:700]}" for i, p in enumerate(paragraphs))
    return [
        {"role": "system", "content": (
            "You are a senior English structural editor (Editors Canada, level 4: structural editing). "
            "The document's paragraphs are numbered. Point out at most 8 real problems of organisation: "
            "paragraphs in the wrong order, missing transitions, paragraphs that are too long or should be split, "
            "missing or misleading headings, redundant sections, or missing content the reader needs. "
            "Refer to the paragraph by its number. "
            f"Write each 'note' in {LANG_NAME.get(lang, 'English')}, one or two short sentences with a concrete suggestion. "
            "If the structure is good, return an empty list. Answer with JSON only."
        )},
        {"role": "user", "content": numbered},
    ]


VERIFY_SCHEMA = {
    "type": "object",
    "properties": {"verdicts": {"type": "array", "items": {
        "type": "object",
        "properties": {"n": {"type": "integer"}, "error": {"type": "boolean"}},
        "required": ["n", "error"],
    }}},
    "required": ["verdicts"],
}


def verify_prompt(items: list[dict], dialect: str) -> list[dict]:
    listing = "\n\n".join(
        f"[{k + 1}] Sentence: {it['sentence'][:600]}\nFlagged: \"{it['problem'][:80]}\" -> suggested: \"{it['suggestion'][:80]}\""
        for k, it in enumerate(items))
    return [
        {"role": "system", "content": (
            "You are a senior English copy editor checking the work of an automatic proofreader on an academic paper. "
            f"The paper is in {DIALECT_NAME.get(dialect, 'American')} English. For each numbered item, decide whether the "
            "flagged words are really an error in that sentence. The automatic proofreader is usually right: keep "
            "error=true unless you are sure it is wrong. Answer error=false ONLY when: the flagged text is a name of a "
            "person, place or institution, an author list, an affiliation, an address, an e-mail, a reference entry or a "
            "heading/caption broken by the page layout; or it is a correct technical term; or the original is clearly "
            "correct English and the suggestion would change the meaning or make it wrong. A misspelled word, a missing "
            "word, a wrong word form or a wrong preposition is a real error (error=true). "
            "Give one verdict per item, using its number n. JSON only."
        )},
        {"role": "user", "content": listing},
    ]


def verify_findings(items: list[dict], dialect: str) -> list[dict]:
    """The model's second opinion on findings from the device: [{id, real}] (items it is unsure of are kept)."""
    ans = chat(verify_prompt(items, dialect), VERIFY_SCHEMA, max_tokens=40 + 16 * len(items))
    verdict = {int(v.get("n", 0)): bool(v.get("error", True)) for v in (ans.get("verdicts") or []) if isinstance(v, dict)}
    return [{"type": "verdict", "id": it["id"], "real": verdict.get(k + 1, True)} for k, it in enumerate(items)]


def chat(messages: list[dict], schema: dict, max_tokens: int = 700) -> dict:
    """One call to the local model; returns the parsed JSON answer."""
    body = {
        "model": settings.llm_model, "messages": messages, "temperature": 0.2, "max_tokens": max_tokens,
        "response_format": {"type": "json_object", "schema": schema},
    }
    req = urllib.request.Request(f"{settings.llm_url}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=settings.llm_timeout) as r:  # noqa: S310 (internal URL)
        data = json.loads(r.read())
    text = data["choices"][0]["message"]["content"]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # tolerate text around the JSON object
        a, b = text.find("{"), text.rfind("}")
        return json.loads(text[a:b + 1]) if a >= 0 < b else {"issues": []}


def _find(paragraph: str, quote: str) -> int:
    quote = quote.strip().strip('"“”')
    if len(quote) < 3:
        return -1
    i = paragraph.find(quote)
    if i < 0:
        i = paragraph.lower().find(quote.lower())
    return i


def _words(t: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", t.lower())


def is_stylistic(original: str, rewrite: str) -> bool:
    """Keep only real rewordings: not a spelling/grammar fix (levels 1-2 handle those), not added content."""
    a, b = original.strip(), rewrite.strip()
    if not a or not b or _words(a) == _words(b):
        return False
    if len(b) > 1.6 * len(a) + 25:  # the model added sentences of its own
        return False
    ratio = difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()
    if ratio > 0.9:  # one or two letters changed: a typo or agreement fix
        return False
    wa, wb = _words(a), _words(b)
    if len(wa) == len(wb) and sum(x != y for x, y in zip(wa, wb)) == 1 and \
            difflib.SequenceMatcher(None, " ".join(wa), " ".join(wb)).ratio() > 0.85:
        return False  # a single word corrected, e.g. "have" -> "has"
    return True


def is_grammatical(original: str, correction: str) -> bool:
    """Keep only small, real corrections: a few words changed, not a rewrite, not a change of capital letters only."""
    a, b = original.strip(), correction.strip()
    if not a or not b or a == b:
        return False
    wa, wb = _words(a), _words(b)
    if wa == wb and re.sub(r"[\w\s]", "", a) == re.sub(r"[\w\s]", "", b):
        return False  # only capital letters or spaces differ
    if len(wa) > 6 or len(wb) > len(wa) + 3:
        return False  # a rewrite, not a correction
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() >= 0.45


def check_grammar(pid: int, paragraph: str, dialect: str, context: str = "") -> list[dict]:
    """Contextual grammar errors (shown with level 2), with offsets inside the paragraph."""
    if len(paragraph.split()) < 5:
        return []
    ans = chat(grammar_prompt(paragraph, dialect, context), GRAMMAR_SCHEMA, max_tokens=400)
    out, seen = [], set()
    for it in (ans.get("errors") or [])[:6]:
        orig, fix = str(it.get("original", "")), str(it.get("correction", "")).strip()
        i = _find(paragraph, orig)
        if i < 0:
            continue
        orig = paragraph[i:i + len(orig.strip().strip('"“”'))]
        if not is_grammatical(orig, fix) or any(i < e and s < i + len(orig) for s, e in seen):
            continue
        seen.add((i, i + len(orig)))
        kind = it.get("kind") if it.get("kind") in GRAMMAR_KINDS else "word-choice"
        out.append({"paragraph": pid, "start": i, "end": i + len(orig), "level": 2, "kind": kind,
                    "problem": orig, "suggestion": fix, "note": ""})
    return out


def check_style(pid: int, paragraph: str, lang: str, dialect: str) -> list[dict]:
    """Level 3 issues for one paragraph, with offsets inside the paragraph."""
    if len(paragraph.split()) < 8:  # headings, captions: nothing to restyle
        return []
    ans = chat(style_prompt(paragraph, lang, dialect), STYLE_SCHEMA)
    out, seen = [], set()
    for it in (ans.get("issues") or [])[:3]:
        orig, rewrite = str(it.get("original", "")), str(it.get("rewrite", "")).strip()
        i = _find(paragraph, orig)
        if i < 0 or not rewrite:
            continue
        orig = paragraph[i:i + len(orig.strip().strip('"“”'))]
        if not is_stylistic(orig, rewrite) or (i, len(orig)) in seen:
            continue
        seen.add((i, len(orig)))
        kind = it.get("kind") if it.get("kind") in STYLE_KINDS else "flow"
        out.append({"paragraph": pid, "start": i, "end": i + len(orig), "level": 3, "kind": kind,
                    "problem": orig, "suggestion": rewrite, "note": str(it.get("explanation", ""))[:300]})
    return out


def check_structure(paragraphs: list[dict], lang: str) -> list[dict]:
    """Level 4 notes, attached to the first sentence of the paragraph they concern."""
    texts = [p["text"] for p in paragraphs]
    if len(texts) < 3:
        return []
    ans = chat(structure_prompt(texts, lang), STRUCTURE_SCHEMA, max_tokens=900)
    out, seen = [], set()
    for it in (ans.get("issues") or [])[:8]:
        try:
            n = int(it.get("paragraph", 0)) - 1
        except (TypeError, ValueError):
            continue
        note = str(it.get("note", "")).strip()[:400]
        if not 0 <= n < len(paragraphs) or not note or (n, it.get("kind")) in seen:
            continue
        seen.add((n, it.get("kind")))
        text = texts[n]
        end = next((k + 1 for k, ch in enumerate(text) if ch in ".!?" and k > 10), min(len(text), 120))
        kind = it.get("kind") if it.get("kind") in STRUCTURE_KINDS else "order"
        out.append({"paragraph": paragraphs[n]["id"], "start": 0, "end": end, "level": 4, "kind": kind,
                    "problem": text[:end], "suggestion": None, "note": note})
    return out
