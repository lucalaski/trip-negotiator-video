# CLAUDE.md: the explainer video kit

This repo makes a short narrated explainer video (an MP4 with captions) from a
storyboard. Read [README.md](README.md) for the steps and
[STANDARDS.md](STANDARDS.md) for the rules the video is judged by.

## Who does what

- **You (Claude Code) write and draw.** You draft `videos/<slug>/storyboard.json`
  and `videos/<slug>/deck.html`, read the slide PNGs, and suggest fixes.
- **The scripts compute.** Voicing, timing, screenshots, the video file and the
  checks are done by `scripts/*.py`. Run them; don't reproduce what they do by hand.
- **The student decides.** They own the words. Each partner rewrites their own scene.

## Rules

1. **Never run `voice.py <slug> --confirm` until the student has said they've
   read `script.md` aloud and are happy with it.** It spends ElevenLabs credits,
   which can't be refunded. Always show the dry run (`voice.py <slug>`) first,
   with the credit cost. `--preview` is free and fine to run any time.
2. **Never edit `script.md`.** It's generated. Edit `storyboard.json`, then run
   `python3 scripts/storyboard.py <slug> --confirm`.
3. **Run `python3 scripts/lint.py <slug>` before showing a draft.** Zero `block`
   findings. Follow STANDARDS.md section 2 when you write: short sentences,
   contractions, no "not X but Y", no stock words, at most one dash a scene.
4. **Start every deck from `templates/deck.html`.** One simple picture per
   sentence, one accent phrase per headline, inline SVG, no logos. After
   `snap.py --confirm`, open the PNGs in `slides/` and check nothing runs off
   the frame.
5. **The walkthrough uses real screenshots of the student's live site** in
   `shots/`. Never invent a screen or draw a fake one of their app.
6. **The ElevenLabs key lives only in `.env`.** Never print it, never put it in
   a command line, a config file, a commit or a chat message. If it shows up in
   `git status`, stop and tell the student.
7. **The video is finished only when `build.py <slug> --confirm` exits 0** with
   both checks passing. Don't call it done before that.
8. **Mispronounced words** go in `config.json` → `pronounce`, never in the script.
9. **MMIS 6299 makes two halves and joins them.** Each partner's half is its own
   project (`<name>-a`, `<name>-b`) with `"max_seconds": 150`, written by that
   partner, voiced with their own key. Draft the defense scenes from what the
   student tells you about their decisions; never invent a reason for them.
   The joined video is finished only when `join.py <a> <b> --out <name> --confirm`
   exits 0. Follow STANDARDS.md's 6299 table.

## Storyboard format

```json
{"title": "...", "max_seconds": 180, "voice_id": "(optional: this video only)",
 "scenes": [{"beat": "hook", "say": "...",
             "show": [{"step": 1}, {"step": 2, "at": 0.5}, {"image": "shots/home.png", "at": 0.8}]}]}
```

Beats: hook, roadmap, section, rehook, payoff, close, body. `step` is a slide in
`deck.html` (`<section class="plate" data-step="N">`). `image` is a file in the
project folder. `at` is the fraction of the scene's narration when the picture
appears. About 150 words is one minute.
