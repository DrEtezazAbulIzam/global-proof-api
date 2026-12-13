"""Quick check of the contextual grammar on the server's real model.

    docker compose exec worker python -m app.selftest

Runs the errors that the on-device checker cannot find (from the hand-written test set in global-proof-lab)
and prints which ones the model caught and how long each took.
"""
from __future__ import annotations

import time

from . import llm

CASES = [  # (dialect, context, paragraph, wrong words, expected correction)
    ("us", "Last year, our clinic introduced a structured referral form.",
     "After six months, the number of incomplete referrals falls by almost half, and the specialists reported that "
     "they could focus on the clinical question.", "falls", "fell"),
    ("uk", "", "The present study compares two groups of first-year students at a large university hospital. "
     "The first group studied the anatomy of the heart using a printed atlas.", "compares", "compared"),
    ("uk", "", "On questions that require memorising names, there was no clear difference between the two groups.",
     "require", "required"),
    ("us", "", "Nurses now ask every patient to bring all their medicines. This step has revealed duplicate prescriptions "
     "and dangerous interaction in a surprising number of cases.", "interaction", "interactions"),
    ("uk", "", "Several students reported that they found it difficult to concentrate on a screen, and some preferred "
     "printed diagram.", "printed diagram", "printed diagrams"),
    ("uk", "", "Teachers should introduce them gradually and collect feedback of both students and staff.", "of", "from"),
    ("uk", "", "Universities should provide training, so that the technology supports learning rather than distracting "
     "for it.", "for", "from"),
    ("us", "", "After that date, it will no longer be possible to enter in new transactions in the old system.", "enter in", "enter"),
    ("uk", "", "This change has raised an important question: do three-dimensional models help students learn as well "
     "as traditional methods.", "methods.", "methods?"),
]


def main() -> None:
    caught = 0
    for dialect, ctx, para, wrong, right in CASES:
        t = time.monotonic()
        found = llm.check_grammar(0, para, dialect, ctx)
        hit = any(wrong.split()[0].strip(".") in f["problem"] and right.split()[-1].strip(".?") in f["suggestion"] for f in found)
        caught += hit
        print(f"{'✓' if hit else '✗'} {wrong!r} -> {right!r}   ({time.monotonic() - t:.1f} s)   model: "
              + "; ".join(f"{f['problem']!r} -> {f['suggestion']!r} [{f['kind']}]" for f in found))
    print(f"\ncaught {caught} of {len(CASES)}")


if __name__ == "__main__":
    main()
