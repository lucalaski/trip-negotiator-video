#!/usr/bin/env python3
"""Put the slides and the voice together into the finished video, with captions.

    python3 scripts/build.py <slug>                       # dry run: timings, missing pieces
    python3 scripts/build.py <slug> --confirm             # out/<slug>.mp4 + out/<slug>.srt
    python3 scripts/build.py <slug> --preview --confirm   # same, with the free preview voice
    python3 scripts/build.py <slug> --check               # re-run the two checks on what's in out/

Each scene shows its pictures for exactly as long as its narration, plus a
short pause. A `show` item's `at` is how far into the scene's narration it
appears (0.5 = halfway). A screenshot from shots/ is fitted onto the navy
background without being stretched.

The video is finished only when both checks pass, and this exits 0 only then:
  1. the MP4 runs as long as the narration (within a quarter of a second);
  2. the captions say exactly the words in script.md, word for word.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import (with_voice, audio_dir, check_fresh, clip_name, config, duration, emit, fail,  # noqa: E402
                  load_storyboard, need, parse_script, project)

TOLERANCE = 0.25


def ff(*args):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *args], capture_output=True, text=True)
    if r.returncode:
        fail(f"ffmpeg failed: {r.stderr[-500:]}")


def fmt(t):
    ms = round(t * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def chunks(text, size):
    """Caption lines of at most `size` words, broken at sentence ends where possible."""
    out = []
    for sent in re.findall(r"[^.?!]+[.?!]*", text.replace("...", "…")):
        words = sent.replace("…", "...").split()
        while words:
            out.append(words[:size])
            words = words[size:]
    return out


def words_of(text):
    return text.split()


def run_checks(proj, slug, cues, expected):
    mp4 = os.path.join(proj, "out", f"{slug}.mp4")
    srt = os.path.join(proj, "out", f"{slug}.srt")
    if not (os.path.isfile(mp4) and os.path.isfile(srt)):
        fail(f"no out/{slug}.mp4 and out/{slug}.srt to check. Build first.")
    got = duration(mp4)
    dur_ok = abs(got - expected) <= TOLERANCE
    blocks = open(srt).read().strip().split("\n\n")
    cap_words = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) >= 3:
            cap_words += " ".join(lines[2:]).split()
    script_words = [w for c in cues for w in words_of(c["text"])]
    cap_ok = cap_words == script_words
    first_diff = None
    if not cap_ok:
        for i, (a, b) in enumerate(zip(cap_words + [None] * len(script_words),
                                       script_words + [None] * len(cap_words))):
            if a != b:
                first_diff = {"word": i + 1, "captions": a, "script": b}
                break
    return {"duration_check": {"ok": dur_ok, "video_seconds": round(got, 3),
                               "narration_seconds": round(expected, 3)},
            "caption_check": {"ok": cap_ok, "caption_words": len(cap_words),
                              "script_words": len(script_words),
                              **({"first_difference": first_diff} if first_diff else {})}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--preview", action="store_true", help="use the free preview voice")
    ap.add_argument("--confirm", action="store_true", help="write the video")
    ap.add_argument("--check", action="store_true", help="only re-check out/")
    args = ap.parse_args()

    cfg = config()
    need("ffmpeg")
    need("ffprobe")
    proj = project(args.slug)
    sb = load_storyboard(proj)
    cfg = with_voice(cfg, sb)
    cues = parse_script(proj)
    check_fresh(proj, sb, cues)
    adir = audio_dir(proj, args.preview)
    gap, fps, W, H = cfg["scene_gap"], cfg["fps"], cfg["width"], cfg["height"]

    # every scene needs its clip for the CURRENT words; a missing one means re-voice
    clips, missing = [], []
    for c in cues:
        p = os.path.join(adir, clip_name(cfg, c["text"]))
        if os.path.isfile(p):
            clips.append(p)
        else:
            missing.append(c["n"])
    if missing:
        flag = " --preview" if args.preview else ""
        fail(f"no audio for scene(s) {missing} with their current words. "
             f"Run: python3 scripts/voice.py {args.slug}{flag} --confirm")
    durs = [duration(p) for p in clips]
    expected = sum(d + gap for d in durs)

    if args.check:
        res = run_checks(proj, args.slug, cues, expected)
        ok = res["duration_check"]["ok"] and res["caption_check"]["ok"]
        emit({"ok": ok, **res})
        sys.exit(0 if ok else 1)

    limit = sb.get("max_seconds", cfg["max_seconds"])
    if expected > limit:
        fail(f"the narration runs {expected:.1f} s, over the {limit} s limit. Cut words "
             f"in storyboard.json, then voice it again.")

    # the timeline: (start, end, picture) for every picture, in seconds
    segs, t = [], 0.0
    for sc, d in zip(sb["scenes"], durs):
        show = sorted(sc["show"], key=lambda a: a.get("at", 0))
        for i, a in enumerate(show):
            start = 0.0 if i == 0 else a.get("at", 0) * d
            end = show[i + 1].get("at", 0) * d if i + 1 < len(show) else d + gap
            pic = (os.path.join(proj, "slides", f"step-{a['step']}.png") if "step" in a
                   else os.path.join(proj, a["image"]))
            segs.append((t + start, t + end, pic))
        t += d + gap
    absent = sorted({os.path.relpath(p, proj) for _, _, p in segs if not os.path.isfile(p)})
    plan = {"scenes": len(cues), "pictures": len(segs), "seconds": round(expected, 1),
            "max_seconds": limit, "voice": "preview" if args.preview else "ElevenLabs"}
    if absent:
        plan["missing_pictures"] = absent
        plan["fix"] = (f"slides/: python3 scripts/snap.py {args.slug} --confirm. "
                       "shots/: save the screenshot under that name.")
    if not args.confirm:
        emit({**plan, "dry_run": True})
        sys.exit(1 if absent else 0)
    if absent:
        emit(plan)
        sys.exit(1)

    out_dir = os.path.join(proj, "out")
    os.makedirs(out_dir, exist_ok=True)
    fit = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
           f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={cfg['background']},setsar=1,format=yuv420p")
    with tempfile.TemporaryDirectory() as tmp:
        vlist, alist = [], []
        for i, (a, b, pic) in enumerate(segs):
            frames = round(b * fps) - round(a * fps)
            if frames <= 0:
                continue
            seg = os.path.join(tmp, f"v{i:04}.mp4")
            ff("-loop", "1", "-i", pic, "-vf", fit, "-r", str(fps), "-frames:v", str(frames),
               "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", seg)
            vlist.append(seg)
        for i, (p, d) in enumerate(zip(clips, durs)):
            wav = os.path.join(tmp, f"a{i:04}.wav")
            ff("-i", p, "-af", "apad", "-t", f"{d + gap:.3f}", "-ar", "44100", "-ac", "1", wav)
            alist.append(wav)
        for name, items in (("v.txt", vlist), ("a.txt", alist)):
            with open(os.path.join(tmp, name), "w") as f:
                f.writelines(f"file '{x}'\n" for x in items)
        video, audio = os.path.join(tmp, "video.mp4"), os.path.join(tmp, "audio.wav")
        ff("-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "v.txt"), "-c", "copy", video)
        ff("-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "a.txt"), "-c", "copy", audio)
        mp4 = os.path.join(out_dir, f"{args.slug}.mp4")
        ff("-i", video, "-i", audio, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", mp4)

    # captions: each scene's words spread over its narration by word count
    blocks, t, n = [], 0.0, 1
    for c, d in zip(cues, durs):
        lines = chunks(c["text"], cfg["caption_words"])
        total = sum(len(x) for x in lines)
        pos = 0
        for words in lines:
            a = t + d * pos / total
            pos += len(words)
            b = t + d * pos / total
            blocks.append(f"{n}\n{fmt(a)} --> {fmt(b)}\n{' '.join(words)}\n")
            n += 1
        t += d + gap
    with open(os.path.join(out_dir, f"{args.slug}.srt"), "w") as f:
        f.write("\n".join(blocks))

    res = run_checks(proj, args.slug, cues, expected)
    ok = res["duration_check"]["ok"] and res["caption_check"]["ok"]
    emit({"ok": ok, **plan, "wrote": [f"videos/{args.slug}/out/{args.slug}.mp4",
                                      f"videos/{args.slug}/out/{args.slug}.srt"], **res})
    sys.exit(0 if ok else 1)
