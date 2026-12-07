#!/usr/bin/env python3
"""Check a script for the habits that make narration sound machine-written.

    python3 scripts/lint.py <slug>

The rules are data, in voice-rules.json. Each finding names the scene, the
rule, the words that tripped it and why. Exits 1 if any finding is a 'block';
voice.py runs the same check and refuses to spend credits on one. A clean run
means none of the measured habits are there. It doesn't mean it sounds like
you: read it aloud.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import ROOT, emit, fail, load_storyboard, parse_script, project  # noqa: E402

CONTRACTION = re.compile(r"\b\w+(n't|'re|'ll|'ve|'d|'m)\b|\b(it|that|here|what|there|let|he|she|who|where)'s\b", re.I)


def rules():
    with open(os.path.join(ROOT, "voice-rules.json")) as f:
        return json.load(f)["rules"]


def sentences(text):
    flat = text.replace("...", "…")  # an ellipsis is a pause, not the end of a sentence
    return [s.strip().replace("…", "...") for s in re.findall(r"[^.?!]+[.?!]?", flat) if s.strip()]


def lint(cues, beats=None):
    out = []

    def hit(r, scene, match):
        out.append({"severity": r["severity"], "rule": r["id"], "scene": scene,
                    "match": match, "reason": r["reason"]})

    for r in rules():
        k = r["kind"]
        if k == "per_script_regex":
            found = [(c["n"], m.group(0)) for c in cues for p in r["patterns"]
                     for m in re.finditer(p, c["text"], re.I)]
            if len(found) > r["max"]:
                for n, m in found:
                    hit(r, n, m)
        elif k == "avg_sentence_words":
            ss = [s for c in cues for s in sentences(c["text"])]
            avg = sum(len(s.split()) for s in ss) / max(len(ss), 1)
            if avg > r["max"]:
                hit(r, None, f"average {avg:.1f} words a sentence")
        elif k == "contraction_rate":
            text = " ".join(c["text"] for c in cues)
            words, n = len(text.split()), len(CONTRACTION.findall(text))
            if words and n * r["min_per_words"] < words:
                hit(r, None, f"{n} contractions in {words} words")
        elif k == "first_scene_words":
            n = len(cues[0]["text"].split())
            if n > r["max"]:
                hit(r, 1, f"{n} words")
        elif k in ("beat_pairs", "last_beat"):
            if not beats or not any(beats):
                continue
            if k == "beat_pairs" and r["if"] in beats and r["then"] not in beats:
                hit(r, None, f"a {r['if']} but no {r['then']}")
            if k == "last_beat" and beats[-1] != r["beat"]:
                hit(r, len(beats), f"last scene is {beats[-1] or 'unmarked'}")
        else:
            for c in cues:
                t = c["text"]
                if k == "regex":
                    for p in r["patterns"]:
                        for m in re.finditer(p, t, re.I):
                            hit(r, c["n"], m.group(0))
                elif k == "phrases":
                    for ph in r["phrases"]:
                        for m in re.finditer(r"\b" + re.escape(ph) + r"\b", t, re.I):
                            hit(r, c["n"], m.group(0))
                elif k == "max_per_scene":
                    n = sum(t.count(ch) for ch in r["chars"])
                    if n > r["max"]:
                        hit(r, c["n"], f"{n} dashes")
                elif k == "chars":
                    for ch in r["chars"]:
                        if ch in t:
                            hit(r, c["n"], ch)
                elif k == "last_sentence":
                    ss = sentences(t)
                    if ss and re.match(r["pattern"], ss[-1], re.I):
                        hit(r, c["n"], ss[-1])
                else:
                    fail(f"voice-rules.json: unknown kind {k!r} in rule {r['id']}")
    return out


def lint_project(proj):
    sb = load_storyboard(proj)
    return lint(parse_script(proj), [s.get("beat") for s in sb["scenes"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    args = ap.parse_args()
    findings = lint_project(project(args.slug))
    blocks = sum(f["severity"] == "block" for f in findings)
    emit({"video": args.slug, "block": blocks, "warn": len(findings) - blocks,
          "findings": findings})
    sys.exit(1 if blocks else 0)
