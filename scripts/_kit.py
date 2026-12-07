"""Shared plumbing for the explainer video kit: config, the API key, project
paths, script.md, and ffprobe.

Claude Code (or you) writes the words and the pictures. These functions only
read, time, fetch and check. Nothing here decides what a video should say.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.elevenlabs.io"
BEATS = ("hook", "roadmap", "section", "rehook", "payoff", "close", "body")
GAP = 0.4  # seconds of quiet after each scene; overridden by config.json "scene_gap"


def fail(msg, code=1):
    sys.stderr.write(f"error: {msg}\n")
    sys.exit(code)


def emit(obj):
    print(json.dumps(obj, indent=2))


def config():
    with open(os.path.join(ROOT, "config.json")) as f:
        return json.load(f)


def need(tool):
    if not shutil.which(tool):
        fail(f"{tool} is not installed. See README.md, 'Setup'.")


# ---------- the key ----------

def load_env():
    """Read KEY=value lines from .env in the repo root into a dict."""
    p = os.path.join(ROOT, ".env")
    out = {}
    if os.path.isfile(p):
        for line in open(p):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def api_key(cfg, required=True):
    name = cfg["api_key_env"]
    key = os.environ.get(name) or load_env().get(name, "")
    if not key or key.startswith("paste-"):
        if required:
            fail(f"no {name}. Copy .env.example to .env and paste your ElevenLabs key "
                 f"into it (README.md, 'Setup', step 3).")
        return None
    return key.strip()


def request(cfg, method, path, body=None, accept="application/json"):
    """One ElevenLabs call. Returns bytes, or stops with the API's own error."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "xi-api-key": api_key(cfg), "Accept": accept,
        **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        fail(f"{method} {path} -> {e.code}: {e.read().decode(errors='replace')[:400]}")
    except urllib.error.URLError as e:
        fail(f"{method} {path} -> {e.reason}")


# ---------- projects ----------

def project(slug):
    d = os.path.join(ROOT, "videos", slug)
    if not os.path.isdir(d):
        fail(f"no project videos/{slug}. Make one with: python3 scripts/new.py {slug}")
    return d


def say(scene):
    return " ".join(scene["say"].split())


def load_storyboard(proj):
    p = os.path.join(proj, "storyboard.json")
    if not os.path.isfile(p):
        fail(f"no {os.path.relpath(p, ROOT)}")
    try:
        sb = json.load(open(p))
    except json.JSONDecodeError as e:
        fail(f"{os.path.relpath(p, ROOT)} is not valid JSON: {e}")
    if not sb.get("scenes"):
        fail("storyboard.json has no scenes")
    for i, s in enumerate(sb["scenes"], 1):
        if not s.get("say", "").strip():
            fail(f"scene {i} has no `say`")
        if s.get("beat") and s["beat"] not in BEATS:
            fail(f"scene {i}: beat {s['beat']!r} is not one of {', '.join(BEATS)}")
        show = s.get("show", [])
        if not show:
            fail(f"scene {i} has nothing in `show`. Every scene needs at least one picture.")
        for a in show:
            if ("step" in a) == ("image" in a):
                fail(f"scene {i}: each `show` item is either a step or an image, not both")
            at = a.get("at", 0)
            if not 0 <= at < 1:
                fail(f"scene {i}: `at` must be from 0 up to (not including) 1, got {at}")
    return sb


HEAD = re.compile(r"^##\s+Scene\s+(\d+)\s*$")


def parse_script(proj):
    """script.md -> [{n, text}]. HTML comments are never voiced or captioned."""
    p = os.path.join(proj, "script.md")
    if not os.path.isfile(p):
        fail(f"no {os.path.relpath(p, ROOT)}. Run: python3 scripts/storyboard.py "
             f"{os.path.basename(proj)} --confirm")
    text = re.sub(r"<!--.*?-->", "", open(p).read(), flags=re.S)
    cues, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = {"n": int(m[1]), "lines": []}
            cues.append(cur)
        elif cur is not None and line.strip():
            cur["lines"].append(line.strip())
    out = [{"n": c["n"], "text": " ".join(c["lines"])} for c in cues]
    if not out:
        fail("script.md has no '## Scene N' headings")
    for c in out:
        if not c["text"]:
            fail(f"scene {c['n']} in script.md has no words")
    return out


def with_voice(cfg, sb):
    """A storyboard may name its own voice_id. Two partners making the two halves
    of one video each keep their own voice, and neither re-voices the other."""
    if sb.get("voice_id"):
        cfg = {**cfg, "voice_id": sb["voice_id"]}
    return cfg


def check_fresh(proj, sb, cues):
    """script.md must say what storyboard.json says, or the audio is for old words."""
    want = [say(s) for s in sb["scenes"]]
    have = [c["text"] for c in cues]
    if want != have:
        fail("script.md is out of date with storyboard.json. Edit the storyboard, then run "
             f"python3 scripts/storyboard.py {os.path.basename(proj)} --confirm")


def voiced(cfg, text):
    """What ElevenLabs hears: the text with config.json 'pronounce' respellings.
    Captions never see these, so a respelling never shows on screen."""
    for word, sound in cfg.get("pronounce", {}).items():
        if not word.startswith("_"):
            text = re.sub(rf"\b{re.escape(word)}\b", sound, text, flags=re.I)
    return text


def clip_name(cfg, text):
    key = json.dumps([cfg["voice_id"], cfg["model_id"], cfg["voice_settings"],
                      voiced(cfg, text)], sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest()[:16] + ".mp3"


def audio_dir(proj, preview):
    return os.path.join(proj, "audio-preview" if preview else "audio")


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        fail(f"ffprobe could not read {path}: {r.stderr.strip()[:200]}")


def credits_per_char(cfg):
    table = cfg["credits_per_char"]
    return table.get(cfg["model_id"], table["default"])
