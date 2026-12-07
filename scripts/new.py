#!/usr/bin/env python3
"""Start a new video: copies templates/ into videos/<slug>/.

    python3 scripts/new.py <slug>

You get storyboard.json (the capstone skeleton, every line marked TODO),
deck.html (the slide template) and an empty shots/ folder for screenshots of
your live site. It refuses to touch a folder that already exists, so it can
never overwrite your work.
"""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import ROOT, emit, fail  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="a short folder name, like roster-app")
    args = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", args.slug):
        fail("use lowercase letters, numbers and dashes for the name, like roster-app")
    dest = os.path.join(ROOT, "videos", args.slug)
    if os.path.exists(dest):
        fail(f"videos/{args.slug} already exists. Pick another name, or work in that one.")
    os.makedirs(os.path.join(dest, "shots"))
    made = []
    for name in ("storyboard.json", "deck.html"):
        shutil.copy(os.path.join(ROOT, "templates", name), os.path.join(dest, name))
        made.append(f"videos/{args.slug}/{name}")
    made.append(f"videos/{args.slug}/shots/")
    emit({"created": made,
          "next": f"Put screenshots of your live site in videos/{args.slug}/shots/, then "
                  f"ask Claude Code to write the storyboard from your README walkthrough."})
