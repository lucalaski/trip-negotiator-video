# Explainer Video Kit

Make a short narrated explainer video of your project with Claude Code and an
ElevenLabs voice. You write the words, Claude Code draws the slides, and a few
small scripts do the voicing, the timing and the video file. You get an MP4
with captions.

It follows Dr. Marshall's video standards, which are in [STANDARDS.md](STANDARDS.md).
Read those first. They're short, and they're how your video is judged.

For CBIS 4210/5210, this is how you make your **2 to 3 minute capstone
presentation video**. For MMIS 6299, it's your **5 minute Phase 8 video**,
made in two halves (see "MMIS 6299: two halves, one video" below).

**Watch how it works (4 min):** https://youtu.be/m4Trke0DY1I

**Step-by-step guide with a checklist:** https://claude.ai/artifact/C2hshEUPGhoLU8wvo6KgPo

## Setup (about 10 minutes)

You need Python 3.10 or newer, Claude Code, and a terminal (Mac, or WSL on Windows).

1. **Use this template.** On GitHub, click *Use this template*, make your own
   copy (private is fine), and clone it. One copy per team is enough.
2. **Install the tools.**
   ```sh
   # Mac
   brew install ffmpeg
   # Windows (WSL) or Linux
   sudo apt install ffmpeg

   python3 -m pip install -r requirements.txt
   python3 -m playwright install chromium
   ```
3. **Get a free ElevenLabs key.** Sign up at elevenlabs.io (the free plan needs
   no card). Open your profile, then *API Keys*, and make a key. Then:
   ```sh
   cp .env.example .env
   ```
   Open `.env` and paste the key after `ELEVENLABS_API_KEY=`. `.env` is in
   `.gitignore`, so it never goes to GitHub. **Never paste the key anywhere else.**
4. **Check it all.**
   ```sh
   python3 scripts/doctor.py
   ```
   Every line should say `"ok": true`. Anything that doesn't tells you how to fix it.

## Making the video: seven steps

Open Claude Code in the repo. It reads [CLAUDE.md](CLAUDE.md) and knows these steps.

```sh
python3 scripts/new.py roster-app                  # 1. start a video (use your own name)
python3 scripts/storyboard.py roster-app --confirm # 2. storyboard.json -> script.md
python3 scripts/lint.py roster-app                 # 3. does it sound like a person?
python3 scripts/voice.py roster-app                # 4. dry run: what it will cost
python3 scripts/voice.py roster-app --confirm      #    then voice it
python3 scripts/snap.py roster-app --confirm       # 5. photograph the slides
python3 scripts/build.py roster-app --confirm      # 6. the MP4 and captions
```

1. **Start it.** `new.py` makes `videos/<name>/` with a storyboard skeleton,
   a slide deck and a `shots/` folder. Save screenshots of your **live site**
   into `shots/`.
2. **Storyboard.** Ask Claude Code to write `storyboard.json` from your
   README's problem walkthrough. Each scene has `say` (the words) and `show`
   (the pictures). Then **each partner rewrites their own scene** in their own
   words. Run `storyboard.py --confirm` to turn it into `script.md`.
3. **Lint it.** `lint.py` flags the habits that make a script sound
   machine-written. Fix every `block` in `storyboard.json`, and run step 2 again.
4. **Read it aloud, then voice it.** Read `script.md` out loud, both of you.
   If a line sounds like a brochure, rewrite it. Then run `voice.py` with no
   flag to see the credit cost, and with `--confirm` to spend it.
5. **Slides.** Claude Code draws the slides in `deck.html`, one picture per
   sentence. `snap.py --confirm` saves each one as a PNG in `slides/`. Look at them.
6. **Build.** `build.py --confirm` puts it together in `out/`. It checks two
   things and only says `"ok": true` when both pass: the video is as long as
   the narration, and the captions match the script word for word.
7. **Turn it in.** Upload the MP4 to YouTube as *Unlisted* (not Private: nobody
   else can open a private video) and add the `.srt` as captions. Put the link at
   the top of your project's README. In class, your team shows it from that link,
   so open it signed out first to check it plays.

## MMIS 6299: two halves, one video

Phase 8's video is **5 minutes at most: 2.5 minutes each**. Each partner makes
their own half in the same repo, with their own ElevenLabs key in their own
`.env` and their own voice, then one of you joins them.

```sh
python3 scripts/new.py ourapp-a          # partner A, on A's computer
python3 scripts/new.py ourapp-b          # partner B, on B's computer
```

1. In each half's `storyboard.json`, set `"max_seconds": 150`. To use your own
   voice, add `"voice_id": "<the voice's ID>"`; it overrides `config.json` for
   that half only, so neither of you re-voices the other.
2. Each partner runs the seven steps on their own half, ending with
   `build.py <half> --confirm` saying `"ok": true`. Commit and push your half,
   `out/` included, so the other partner has both (`.env` is never committed).
3. Join them:
   ```sh
   python3 scripts/join.py ourapp-a ourapp-b --out ourapp          # dry run
   python3 scripts/join.py ourapp-a ourapp-b --out ourapp --confirm
   ```
   It checks the joined video runs as long as both halves, no more than 5
   minutes, and the captions match both scripts word for word.
4. Upload `videos/ourapp/out/ourapp.mp4` to YouTube as *Unlisted*, add the
   `.srt` as captions, and put the link on the Phase 8 form. Open it signed out
   first to check it plays.

STANDARDS.md has the 6299 table: who covers what, and where the defense goes.

**Try it for free first.** `--preview` swaps the ElevenLabs voice for a free
placeholder (the Mac's built-in voice, or silence elsewhere), so you can check
the timing and the slides without spending anything:

```sh
python3 scripts/voice.py roster-app --preview --confirm
python3 scripts/build.py roster-app --preview --confirm
python3 scripts/join.py ourapp-a ourapp-b --out ourapp --confirm   # 6299: preview halves join too
```

`videos/example/` is a finished sample about a made-up app. Run the seven
steps on `example` to see the whole thing work before you start yours.

## What it costs

The free plan gives about 10,000 credits a month. With the default model, one
character of script is one credit, so a 3-minute script (about 450 words, 2,500
characters) costs about 2,500 credits. You can voice it several times.

Each scene is cached. Change one scene and only that scene is voiced again.
Changing the voice or the model in `config.json` re-voices **everything**.

If you run out, narrate the missing scenes yourself. The video still counts.

## Troubleshooting

| Message | What to do |
|---|---|
| `no ELEVENLABS_API_KEY` | Step 3 of Setup: make `.env` and paste the key. |
| `401` from ElevenLabs | The key is wrong or was deleted. Make a new one and paste it into `.env`. |
| `voice in config.json` fails | Pick a voice on elevenlabs.io (*Voices*), copy its ID into `config.json`. |
| `script.md is out of date` | You edited the storyboard. Run `storyboard.py <name> --confirm`. |
| `no audio for scene(s)` | You changed those words. Run `voice.py <name> --confirm` again. |
| `missing_pictures` | Run `snap.py`, or save the screenshot under the name the storyboard uses. |
| A word is said wrong | Add it to `pronounce` in `config.json`, never to the script. |
| `over the 180 s limit` | Cut words. About 150 words is one minute. |
| `over the 300 s limit` (join) | The halves are too long together. Cut words in one, voice it and build it again. |
