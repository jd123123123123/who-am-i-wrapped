---
name: who-am-i-wrapped
description: >-
  Turns "Who am I, according to ChatGPT/Claude/Gemini?" one-word answers (film, animal, weather, colour, scent, city, song, season, drink, word of the year) into cinematic Instagram posters - one real, openly licensed photo full-bleed with the answer, the AI's reason, a short explanation and a quote from earlier chats (checked for privacy) and the other answers set on top, in feed (4:5) and story (9:16) sizes, with the photo credit the licence requires. Use this whenever someone wants a "ChatGPT Wrapped" / "AI Wrapped" / "wer bin ich laut ChatGPT" poster, shares a list like "Film: Interstellar, Tier: Wolf ...", asks which movie/animal/city they are and wants it as an image, or wants story/feed graphics from such answers - even if they don't say "poster".
license: MIT (code). Bundled fonts are SIL OFL 1.1.
compatibility: Python 3.9+ with Pillow (numpy optional). Photo search needs network access to commons.wikimedia.org and wikidata.org; without it the posters render on a dark background.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/go.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/ask.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/series.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/poster.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/stable.py" *)
argument-hint: "[answers.json | pasted list | chatgpt|claude|gemini] [de|en]"
metadata:
  version: "3.2.0"
---

# Who am I? Wrapped

One poster per answer: a real, openly licensed photo that *feels* like the answer, the answer huge, the AI's reason, the other nine answers and the photo credit. Stories add an explanation and a short quote from the user's chats.

**Paths.** `${CLAUDE_SKILL_DIR}` is the folder of this SKILL.md. Claude Code fills it in; where it still reads literally `${CLAUDE_SKILL_DIR}` (claude.ai, ChatGPT, other agents), use the absolute path of this folder instead. Run everything from the user's working folder.

**Do the whole job without asking.** Make every choice yourself (photos, crops, missing reasons, search words) and list them in one line at the end. Ask only when there are no answers and you know nothing about the user. The scripts end with `NEXT:` lines: follow them.

## 1. Answers

A list the user pasted (any AI, screenshot, JSON) is used as it is: keep their spelling and the AI's reasons word for word. Never write quotes yourself. Otherwise:
- **You are their chat assistant and remember their chats** (ChatGPT, Claude, Gemini app with memory): you *are* the AI the trend asks. Get the free-mode prompt with `python3 "${CLAUDE_SKILL_DIR}/scripts/ask.py" open --print --lang en` (or `de`; if you cannot run scripts, the "Free mode" section of `references/prompt.<lang>.md`) and answer it yourself, from memory only, following its privacy rules. `ki` = your own name. Memory off or empty: say so in one line (settings: "Turn memory on" in that file) or ask 3-4 light questions and say the answers rest on them.
- **You are a coding agent without their chats**: run `python3 "${CLAUDE_SKILL_DIR}/scripts/ask.py" open --ai chatgpt --lang de` (their AI and language). Pass on its two lines; when they say done, `python3 "${CLAUDE_SKILL_DIR}/scripts/ask.py" read` saves `answers.json`. If it says the clipboard holds something else, ask them to press "Copy" again or paste the reply.
- **No browser or clipboard** (`opened=False copied=False`): put the output of `ask.py open --print` in your reply as one code block and ask them to paste the reply back.

Complete `answers.json` so every poster gets everything:
- **reasons:** one sentence (max. 15 words) per answer; write missing ones in the user's language and say which ones you wrote.
- **search:** 2-4 concrete English words per answer for a photo that *feels* like it: subject plus light or weather. Film and song: a scene, never the title (*Interstellar* → "milky way desert night"). Abstract answers, scents and colours: a scene ("Cedarwood" → "cedar forest mist", "Electric blue" → "blue neon tunnel night"). Drinks: a place and light ("espresso bar morning light").

```json
{"answers": {"film": "Interstellar", "animal": "Wolf", "weather": "Summer storm", "colour": "Electric blue", "scent": "Cedarwood",
             "city": "Copenhagen", "song": "Midnight City", "season": "Spring", "drink": "Espresso", "word": "Fresh start"},
 "reasons": {"animal": "Independent and driven, yet close to your people."},
 "explanations": {"animal": "Two or three sentences on what in the chats this rests on."},
 "moments": {"animal": "A short moment from earlier chats, at most 20 words."},
 "search": {"film": "milky way desert night", "animal": "grey wolf snow"},
 "ki": "Claude", "handle": "@theirhandle", "lang": "en"}
```

German keys (`antworten`, `gruende`, `tier` …) work too and give German labels. `lang` = the user's language, `handle` empty unless given, `ki` = the assistant's name on the poster.

**Quotes are public.** `go.py` prints every quote as it will appear. Quotes on the warning list (health, money, relationships, family, addresses, work, religion, politics) are held back; personal data (e-mail, phone, API key, IBAN, card number) is removed from every text and cannot be approved. Never approve them yourself and do not stop for it: render, then list them in the hand-over. After the user's OK, add `"quotes_ok": ["city"]` to `answers.json` and re-render with `--keep`. `--no-quotes` leaves out every quote everywhere.

**Stable mode** (same answers every run): follow `references/stable-mode.md`.

## 2. Photos: one look for all ten

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/go.py" answers.json --plan
```

Searches Wikimedia Commons (free licences; your words first, then Wikidata *depicts*, so "Wolf" finds the animal), drops posters, scans, maps and artworks, ranks the rest and writes `work/board.jpg` (best four per answer, about 1,320 image tokens) and `work/picks.json` (0 everywhere). **Read the board once**, change picks only where its `NEXT:` criteria say photo 0 is wrong. Do not open per-search contact sheets.

## 3. Render and check

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/go.py" answers.json --out posters/
```

Downloads the picks with credits and writes `posters/feed/` (cover, ten posters, summary), `posters/story/`, `posters/story.html` (the tap-through page; opens in the browser, never Read it: ~10 MB), `caption.txt` with the credit block, `quotes.txt`, `report.json` and `review.jpg`. It prints a short check list: **Read `review.jpg` once** and fix only what that list or your eyes flag, with the commands it prints.

## 4. Hand over

Name `posters/story.html` first (to watch and save from; in claude.ai or ChatGPT hand over that file). Then the folders, `caption.txt` pasted into your reply, one line with your choices ("Photos: wolf in snow, Nyhavn at dusk …; reasons for colour and drink written by me") and any held-back quotes. Feed = one carousel in file order. CC BY and CC BY-SA require author, licence, source and a note on changes: the caption block does that, and posters with a CC BY-SA photo are shared under CC BY-SA 4.0 (the caption says so).

## Rules

- **Films and songs:** no stills, posters, album covers or artist photos (copyrighted); `go.py` never uses depicts for them. Users who insist can use the web tool `poster.html` (style "Raster", their own TMDB key).
- **Own photos win:** add `{"file": "...", "credit": "Photo: their name"}` for that category under `photos` in `work/series.json` and run `python3 "${CLAUDE_SKILL_DIR}/scripts/series.py" work/series.json --out posters/`.
- **Commons, one run at a time.** Parallel runs get blocked, and a blocked request looks like an empty result.
- **No network** (ChatGPT and some sandboxes): render without photos (calm dark posters) instead of waiting, and offer an upload of one photo per answer or https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/poster.html (finds photos in the browser).

More in `scripts/`: `poster.py --preview-crops` (six crop options), `find_photo.py` (Commons search, credits), `answers.py` (parser, quote checks), `stable.py`. Fonts: SIL OFL 1.1.
