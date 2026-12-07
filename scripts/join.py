#!/usr/bin/env python3
"""Join two partners' halves into one video, with one set of captions.

    python3 scripts/join.py <part-a> <part-b> --out <name>             # dry run
    python3 scripts/join.py <part-a> <part-b> --out <name> --confirm   # write it

For MMIS 6299: each partner makes their own half (2.5 minutes, their own voice and
their own ElevenLabs key) with the seven steps, builds it, and pushes it (out/ is
committed). Each half's captions must match its script.md, and it must fit its own
limit. This puts part A first and part B after it and writes
videos/<name>/out/<name>.mp4 and .srt. Preview halves join the same way.

The joined video is finished only when both checks pass, and this exits 0 only then:
  1. it runs as long as the two halves together (within a quarter of a second),
     and no longer than the limit (config.json "join_max_seconds", 300);
  2. its captions are part A's script then part B's, word for word.
"""
import argparse
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import ROOT, config, duration, emit, fail, load_storyboard, need, parse_script, project  # noqa: E402
from build import TOLERANCE, ff, fmt  # noqa: E402

STAMP = re.compile(r"(\d+):(\d+):(\d+),(\d+)")


def secs(stamp):
    h, m, s, ms = map(int, STAMP.fullmatch(stamp.strip()).groups())
    return h * 3600 + m * 60 + s + ms / 1000


def read_srt(path):
    """-> [(start, end, text)]"""
    out = []
    for block in open(path).read().strip().split("\n\n"):
        lines = block.splitlines()
        if len(lines) >= 3 and "-->" in lines[1]:
            a, b = lines[1].split("-->")
            out.append((secs(a), secs(b), " ".join(lines[2:])))
    return out


def built(slug):
    """A half's video, captions and script words, from what is committed: no audio
    needed, so one partner can join the other's half. Refuses a half that isn't finished."""
    proj = project(slug)
    mp4 = os.path.join(proj, "out", f"{slug}.mp4")
    srt = os.path.join(proj, "out", f"{slug}.srt")
    if not (os.path.isfile(mp4) and os.path.isfile(srt)):
        fail(f"videos/{slug}/out/ has no {slug}.mp4 and {slug}.srt. Build it "
             f"(build.py {slug} --confirm), or pull your partner's push.")
    words = [w for c in parse_script(proj) for w in c["text"].split()]
    cap = [w for _, _, t in read_srt(srt) for w in t.split()]
    if cap != words:
        fail(f"videos/{slug}: its captions don't match its script.md. The script changed "
             f"after it was built. Voice and build it again.")
    seconds = duration(mp4)
    limit = load_storyboard(proj).get("max_seconds", config()["max_seconds"])
    if seconds > limit + TOLERANCE:
        fail(f"videos/{slug} runs {seconds:.1f} s, over its {limit} s limit. Cut words, "
             "voice it and build it again.")
    return {"slug": slug, "mp4": mp4, "srt": srt, "seconds": seconds, "words": words}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part_a")
    ap.add_argument("part_b")
    ap.add_argument("--out", required=True, help="name of the joined video")
    ap.add_argument("--confirm", action="store_true", help="write the joined video")
    args = ap.parse_args()

    cfg = config()
    need("ffmpeg")
    need("ffprobe")
    if args.out in (args.part_a, args.part_b):
        fail("--out must be a new name, not one of the halves")
    limit = cfg.get("join_max_seconds", 300)
    a, b = built(args.part_a), built(args.part_b)
    expected = a["seconds"] + b["seconds"]
    plan = {"part_a": {"slug": a["slug"], "seconds": round(a["seconds"], 1)},
            "part_b": {"slug": b["slug"], "seconds": round(b["seconds"], 1)},
            "seconds": round(expected, 1), "max_seconds": limit}
    if expected > limit:
        fail(f"the two halves run {expected:.1f} s together, over the {limit} s limit. "
             "Cut words in one half, voice it and build it again.")
    if not args.confirm:
        emit({**plan, "dry_run": True})
        sys.exit(0)

    out_dir = os.path.join(ROOT, "videos", args.out, "out")
    os.makedirs(out_dir, exist_ok=True)
    mp4 = os.path.join(out_dir, f"{args.out}.mp4")
    srt = os.path.join(out_dir, f"{args.out}.srt")
    with tempfile.TemporaryDirectory() as tmp:
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            f.write(f"file '{a['mp4']}'\nfile '{b['mp4']}'\n")
        # re-encode rather than copy: two halves voiced on two machines may differ slightly
        ff("-f", "concat", "-safe", "0", "-i", lst,
           "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-r", str(cfg["fps"]),
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "1",
           "-movflags", "+faststart", mp4)

    cues = read_srt(a["srt"]) + [(s + a["seconds"], e + a["seconds"], t) for s, e, t in read_srt(b["srt"])]
    with open(srt, "w") as f:
        f.write("\n".join(f"{i}\n{fmt(s)} --> {fmt(e)}\n{t}\n" for i, (s, e, t) in enumerate(cues, 1)))

    got = duration(mp4)
    dur_ok = abs(got - expected) <= TOLERANCE and got <= limit + TOLERANCE
    cap_words = [w for _, _, t in read_srt(srt) for w in t.split()]
    script_words = a["words"] + b["words"]
    cap_ok = cap_words == script_words
    ok = dur_ok and cap_ok
    emit({"ok": ok, **plan,
          "wrote": [f"videos/{args.out}/out/{args.out}.mp4", f"videos/{args.out}/out/{args.out}.srt"],
          "duration_check": {"ok": dur_ok, "video_seconds": round(got, 3),
                             "halves_seconds": round(expected, 3)},
          "caption_check": {"ok": cap_ok, "caption_words": len(cap_words),
                            "script_words": len(script_words)}})
    sys.exit(0 if ok else 1)
