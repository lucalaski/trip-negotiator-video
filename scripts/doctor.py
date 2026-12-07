#!/usr/bin/env python3
"""Is everything the kit needs installed and set up? Read-only.

    python3 scripts/doctor.py

Checks Python, ffmpeg, Playwright and its browser, your ElevenLabs key, that
the voice in config.json exists on your account, and how many credits you
have left this month. Exits 1 if anything needed is missing, and says how to
fix it.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import api_key, config, emit, request  # noqa: E402

cfg = config()
checks = []


def check(name, ok, fix=None, **info):
    checks.append({"check": name, "ok": bool(ok), **info, **({} if ok else {"fix": fix})})


check("python 3.10+", sys.version_info >= (3, 10), "Install Python 3.10 or newer.",
      version=sys.version.split()[0])
for tool in ("ffmpeg", "ffprobe"):
    check(tool, shutil.which(tool),
          "Mac: brew install ffmpeg. Windows (WSL) or Linux: sudo apt install ffmpeg.")
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        exe = p.chromium.executable_path
    check("playwright chromium", os.path.isfile(exe),
          "Run: python3 -m playwright install chromium")
except ImportError:
    check("playwright", False, "Run: python3 -m pip install -r requirements.txt, then "
                               "python3 -m playwright install chromium")
check("say (free preview voice, Mac only)", True,
      note="found" if shutil.which("say") else "not found: --preview will use silence instead")

key = api_key(cfg, required=False)
check(f"{cfg['api_key_env']} in .env", key,
      "Copy .env.example to .env and paste your ElevenLabs API key into it. "
      "README.md, 'Setup', step 3.")
if key:
    v = json.loads(request(cfg, "GET", f"/v1/voices/{cfg['voice_id']}"))
    check("voice in config.json", v.get("voice_id") == cfg["voice_id"],
          "Pick a voice on elevenlabs.io (Voices), copy its ID into config.json 'voice_id'.",
          voice=v.get("name"))
    sub = json.loads(request(cfg, "GET", "/v1/user/subscription"))
    used, limit = sub.get("character_count", 0), sub.get("character_limit", 0)
    check("credits", limit - used > 0, "You're out of credits this month. Narrate the rest "
          "yourself, or wait for the reset.", plan=sub.get("tier"), used=used, limit=limit,
          left=limit - used)

ok = all(c["ok"] for c in checks)
emit({"ok": ok, "checks": checks})
sys.exit(0 if ok else 1)
