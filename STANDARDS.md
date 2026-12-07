# Dr. Marshall's video standards

These are the rules Dr. Marshall uses for his own explainer videos, written
for your project video. The scripts check some of them. The rest are up to you.

## 1. The shape of a video

Every scene has a job, called its **beat**. Put the beat on each scene in
`storyboard.json`.

| Beat | What it does | Example |
|---|---|---|
| `hook` | Scene 1, under 40 words. A claim and a promise. It opens a question the video answers. | "Our office types in forty rosters by hand. By the end, you'll watch a captain do it from her phone in under two minutes." |
| `roadmap` | Says what's coming, with numbers. | "Two things. The first is the walkthrough. The second is who built what." |
| `section` | Starts a part. | "I'm Jordan, and I built the roster side." |
| `rehook` | Ends a part with the question the next part answers. | "So where do those names go?" |
| `payoff` | Closes the hook's question by showing the real thing. | "One minute and forty seconds." |
| `close` | The last scene. What you'd do next, or one thing to try. | "Next, we'd add reminder emails." |
| `body` | Anything else. | |

**For the capstone video (2 to 3 minutes):**

| Part | Beat | Roughly |
|---|---|---|
| The problem and who has it | `hook` | 20 seconds |
| The walkthrough: one person, one problem, on your live site | `body`, then `payoff` | 1 minute |
| Each partner's component | `section`, one each | 1 minute, 30 seconds each |
| What you'd do next | `close` | 15 seconds |

**Each partner writes their own scene.** You'll be asked about your component
in class after the video plays, so the words about it should be yours.

**For MMIS 6299 Phase 8 (5 minutes: 2.5 each, two halves joined):**

Each partner makes their own half, about 375 words, with their own voice. Then
`join.py` puts them together. The defense is in your script, so write it in
your own reasoning, not a summary of what you built.

| Half | Part | Beat | Roughly |
|---|---|---|---|
| A | The outcome in one sentence: what it does, and whether it worked | `hook` | 15 seconds |
| A | Three claims, each with its evidence and a "which means that" | `body` | 45 seconds |
| A | The walkthrough: public site, log in, the core task, on your live iscs2 app | `body`, then `payoff` | 1 minute |
| A | Defense: a real alternative you rejected, and why | `section` | 20 seconds |
| A | Defense: the weakest part of what you built, and how you know | `rehook` | 10 seconds |
| B | The dashboard, and what the core task just changed on it | `section`, then `payoff` | 45 seconds |
| B | The part that didn't work, from your Phase 7 won't-fix list | `body` | 20 seconds |
| B | Defense: something you didn't do (acknowledge, reason, tradeoff) | `body` | 25 seconds |
| B | Defense: something you still don't know, and how you'd find out | `body` | 20 seconds |
| B | Defense: a question about your partner's half, answered by you | `body` | 25 seconds |
| B | What you'd do next | `close` | 15 seconds |

Put `"max_seconds": 150` in each half's storyboard. Each half says who's
talking ("I'm Jordan, and I built the dashboard") in its first scene.

## 2. Write it the way you talk

The script is heard, not read. `lint.py` checks for the habits that make a
script sound machine-written, and `voice.py` won't spend credits until the
`block` ones are gone.

**Blocked:**
- "Not just X, Y" and "it's not X, it's Y". Say the positive thing.
- Stock words: delve, seamless, leverage, showcase, unlock, robust, "serves as", "dive in" and the rest in `voice-rules.json`. Use the plain word.
- More than one dash in a scene. Use a full stop, a comma or an ellipsis.
- Arrows, bullets and emoji.

**Warned:**
- More than one list of three in the whole video.
- A short slogan to end a scene ("That's teamwork made simple."). End on the point.
- Long sentences. Keep the average under 18 words.
- Too few contractions. People say "it's" and "we'd".

Passing the linter doesn't mean it sounds like you. **Read it aloud before you
spend any credits.** That's the real test. Talk to one person. One idea a
sentence. Say the real reason: "we did this because...".

Pauses come from punctuation: full stops, commas, and an ellipsis for a longer
pause. If the voice says a word wrong, fix it in `config.json` → `pronounce`,
never in the script, because the script is also the captions.

## 3. The picture

- **One simple picture per sentence.** The picture should change every 4 to 6
  seconds. Use `at` in `show` to switch pictures partway through a scene.
- **A short headline with one accent phrase.** Draw the idea; don't write it out.
- **Text never moves.** No typing effects, no sliding titles.
- **No music and no sound effects.** The energy comes from the writing and the cuts.
- **No other company's logo or mascot** in a drawing.

## 4. Nothing on screen is invented

- **The walkthrough uses real screenshots of your live site**, with your seeded
  data. No mock-ups, no screenshots from localhost.
- **No secrets on screen.** No API keys, passwords or `.env` contents. Check every screenshot.
- **No other people's data.** Use your seeded test data, never a real person's
  information.
- **The captions match the script word for word.** `build.py` checks this, and
  the length, and only says `"ok": true` when both pass.

## 5. How the work goes

When something breaks, use the same three steps Dr. Marshall teaches for
everything:

1. **Find it.** Pin down exactly what's wrong. ("Scene 4 runs 50 seconds.")
2. **Plan it with Claude.** Talk it through and come up with a few fixes.
3. **Build it.** Pick one and do it. Then check it.

## 6. Costs and keys

- Credits are the one thing you can't get back. Always look at the dry run
  (`voice.py` with no flag) before `--confirm`.
- Your ElevenLabs key lives in `.env` and nowhere else. A committed key fails
  your project's No Secrets criterion, the same as a database password. If
  you ever commit it, delete the key on elevenlabs.io and make a new one.
