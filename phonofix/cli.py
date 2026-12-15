"""Command-line version, handy for quick checks without the browser.

    python -m phonofix.cli think my_recording.wav
"""

from __future__ import annotations

import argparse

from .audio import prepare
from .coach import UnknownWordError, analyze
from .recognizer import get_recognizer

COLORS = {"match": "\033[32m", "accent": "\033[36m", "substitution": "\033[31m",
          "missing": "\033[31m", "extra": "\033[33m"}
RESET = "\033[0m"


def main() -> None:
    parser = argparse.ArgumentParser(description="Check how you pronounced one word.")
    parser.add_argument("word")
    parser.add_argument("wav", help="recording of the word (WAV/FLAC/OGG)")
    parser.add_argument("--backend", choices=["wav2vec2", "allosaurus"], default=None)
    args = parser.parse_args()

    with open(args.wav, "rb") as f:
        samples = prepare(f.read())
    phones = get_recognizer(args.backend).recognize(samples)
    try:
        r = analyze(args.word, phones)
    except UnknownWordError:
        raise SystemExit(f"'{args.word}' isn't in CMUdict.")

    print(f"Expected: {r.expected_ipa}")
    print(f"Heard:    [{''.join(r.heard)}]")
    cells = []
    for p in r.alignment:
        label = p.expected if p.status != "extra" else f"+{p.heard}"
        if p.status == "substitution":
            label = f"{p.expected}→{p.heard}"
        elif p.status == "missing":
            label = f"{p.expected}→∅"
        cells.append(f"{COLORS[p.status]}{label}{RESET}")
    print("Compare:  " + " ".join(cells))
    print(f"Score:    {r.score}/100")
    for fb in r.feedback:
        print(f"\n• {fb['headline']}")
        for d in fb["details"]:
            print(f"  {d}")
        if fb["tip"]:
            print(f"  Tip: {fb['tip']}")


if __name__ == "__main__":
    main()
