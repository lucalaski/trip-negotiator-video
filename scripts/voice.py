#!/usr/bin/env python3
"""Voice every scene in script.md.

    python3 scripts/voice.py <slug>                     # dry run: characters, credits, what's cached
    python3 scripts/voice.py <slug> --preview --confirm # free placeholder voice, to time and build
    python3 scripts/voice.py <slug> --confirm           # ElevenLabs: spends credits

One MP3 per scene, named by a hash of (voice, model, settings, words). Change
one scene and only that scene is voiced again; everything else is cached and
free. audio/cues.json records each clip and how long it runs; build.py reads it.

--preview never calls ElevenLabs. It uses the Mac's built-in `say` voice, or
silence at 150 words a minute where `say` isn't available, and writes to
audio-preview/ so it never mixes with the real voice.

Credits are the one thing you can't get back, so the dry run always shows the
bill first. It refuses to voice a script with any lint 'block' finding.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import (with_voice, api_key, audio_dir, check_fresh, clip_name, config, credits_per_char,  # noqa: E402
                  duration, emit, fail, load_storyboard, need, parse_script, project,
                  request, voiced)
from lint import lint  # noqa: E402


def preview_clip(cfg, text, out):
    with tempfile.TemporaryDirectory() as tmp:
        if shutil.which("say"):
            aiff = os.path.join(tmp, "p.aiff")
            subprocess.run(["say", "-o", aiff, voiced(cfg, text)], check=True)
            src = ["-i", aiff]
        else:
            secs = max(1.0, len(text.split()) / cfg["words_per_minute"] * 60)
            src = ["-f", "lavfi", "-t", f"{secs:.2f}", "-i", "anullsrc=r=44100:cl=mono"]
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", *src, "-ac", "1", "-ar", "44100",
                            "-b:a", "128k", out + ".part.mp3"], capture_output=True, text=True)
        if r.returncode:
            fail(f"ffmpeg could not make the preview clip: {r.stderr[-300:]}")
        os.replace(out + ".part.mp3", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--preview", action="store_true", help="free placeholder voice, no credits")
    ap.add_argument("--confirm", action="store_true", help="actually make the audio")
    args = ap.parse_args()

    cfg = config()
    need("ffmpeg")
    need("ffprobe")
    proj = project(args.slug)
    sb = load_storyboard(proj)
    cfg = with_voice(cfg, sb)
    cues = parse_script(proj)
    check_fresh(proj, sb, cues)

    findings = lint(cues, [s.get("beat") for s in sb["scenes"]])
    blocks = [f for f in findings if f["severity"] == "block"]
    if blocks:
        emit({"refused": "script.md breaks voice-rules.json. Fix these in storyboard.json, "
                         "run storyboard.py --confirm, then try again.", "block": blocks})
        sys.exit(1)

    adir = audio_dir(proj, args.preview)
    todo = [c for c in cues if not os.path.isfile(os.path.join(adir, clip_name(cfg, c["text"])))]
    chars_new = sum(len(voiced(cfg, c["text"])) for c in todo)
    summary = {
        "mode": "preview (free, not ElevenLabs)" if args.preview else "ElevenLabs",
        "scenes": len(cues), "cached": len(cues) - len(todo), "to_voice": len(todo),
        "chars_total": sum(len(voiced(cfg, c["text"])) for c in cues),
        "chars_to_voice": chars_new,
        "credits_to_spend": 0 if args.preview else round(chars_new * credits_per_char(cfg)),
        "voice_id": cfg["voice_id"], "model_id": cfg["model_id"],
        "warnings": [f"scene {f['scene']}: {f['rule']}: {f['match']}" for f in findings],
    }
    if not args.preview:
        if api_key(cfg, required=False):
            import json as _j
            sub = _j.loads(request(cfg, "GET", "/v1/user/subscription"))
            left = sub.get("character_limit", 0) - sub.get("character_count", 0)
            summary["credits_left"] = left
            if summary["credits_to_spend"] > left:
                summary["warning"] = ("not enough credits left this month for every scene. "
                                      "Shorten it, or voice what you can and narrate the rest yourself.")
        else:
            summary["credits_left"] = "unknown: no key in .env yet"

    if not args.confirm:
        summary["dry_run"] = True
        summary["would_voice"] = [{"scene": c["n"], "chars": len(c["text"])} for c in todo]
        emit(summary)
        sys.exit(0)

    os.makedirs(adir, exist_ok=True)
    qs = urllib.parse.urlencode({"output_format": cfg["output_format"]})
    for c in todo:
        out = os.path.join(adir, clip_name(cfg, c["text"]))
        if args.preview:
            preview_clip(cfg, c["text"], out)
        else:
            audio = request(cfg, "POST", f"/v1/text-to-speech/{cfg['voice_id']}?{qs}",
                            body={"text": voiced(cfg, c["text"]), "model_id": cfg["model_id"],
                                  "voice_settings": cfg["voice_settings"]},
                            accept="audio/mpeg")
            if len(audio) < 1000:
                fail(f"scene {c['n']} came back {len(audio)} bytes, which isn't audio")
            with open(out + ".part", "wb") as f:
                f.write(audio)
            os.replace(out + ".part", out)
        sys.stderr.write(f"voiced scene {c['n']}\n")

    manifest = []
    for c in cues:
        p = os.path.join(adir, clip_name(cfg, c["text"]))
        manifest.append({"scene": c["n"], "text": c["text"], "clip": os.path.basename(p),
                         "duration": round(duration(p), 3)})
    with open(os.path.join(adir, "cues.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    summary["voiced"] = len(todo)
    summary["narration_seconds"] = round(sum(m["duration"] for m in manifest), 1)
    emit(summary)
