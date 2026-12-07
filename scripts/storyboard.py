#!/usr/bin/env python3
"""Turn storyboard.json into script.md, the words the voice will say.

    python3 scripts/storyboard.py <slug>             # dry run: scenes, words, rough length
    python3 scripts/storyboard.py <slug> --confirm   # write script.md

Each scene's `say` becomes one scene in script.md. Its `beat` goes in as an
HTML comment, so it is never voiced and never captioned. script.md is
generated: edit storyboard.json, then run this again.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import config, emit, load_storyboard, project, say  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--confirm", action="store_true", help="write script.md")
    args = ap.parse_args()

    cfg = config()
    proj = project(args.slug)
    sb = load_storyboard(proj)
    words = [len(say(s).split()) for s in sb["scenes"]]
    secs = sum(w / cfg["words_per_minute"] * 60 + cfg["scene_gap"] for w in words)
    limit = sb.get("max_seconds", cfg["max_seconds"])
    out = {"scenes": len(words), "words": sum(words), "est_seconds": round(secs),
           "max_seconds": limit}
    if secs > limit:
        out["warning"] = f"about {round(secs)} s of narration is over the {limit} s limit. Cut words."
    if not args.confirm:
        emit({**out, "dry_run": True})
        sys.exit(0)

    lines = ["<!-- Generated from storyboard.json. Edit the storyboard, not this file. -->", ""]
    for i, s in enumerate(sb["scenes"], 1):
        lines.append(f"## Scene {i}")
        if s.get("beat"):
            lines.append(f"<!-- beat: {s['beat']} -->")
        lines += [say(s), ""]
    path = os.path.join(proj, "script.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    emit({**out, "wrote": os.path.relpath(path)})
