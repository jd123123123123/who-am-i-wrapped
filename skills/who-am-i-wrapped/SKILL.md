---
name: who-am-i-wrapped
description: >-
  Turns "Who am I, according to ChatGPT/Claude/Gemini?" one-word answers (film, animal, weather, colour, scent, city, song, season, drink, word of the year) into cinematic Instagram posters - one real, openly licensed photo full-bleed with the answer, the AI's reason, a short explanation and a quote from earlier chats (checked for privacy) and the other answers set on top, in feed (4:5) and story (9:16) sizes, with the photo credit the licence requires. Use this whenever someone wants a "ChatGPT Wrapped" / "AI Wrapped" / "wer bin ich laut ChatGPT" poster, shares a list like "Film: Interstellar, Tier: Wolf ...", asks which movie/animal/city they are and wants it as an image, or wants story/feed graphics from such answers - even if they don't say "poster".
license: MIT (code). Bundled fonts are SIL OFL 1.1.
compatibility: Python 3.9+ with Pillow (numpy optional). Photo search needs network access to commons.wikimedia.org and wikidata.org; without it the posters render on a dark background.
metadata:
  version: "3.0.0"
---

# Who am I? Wrapped

One poster per answer: a real photo that *feels* like the answer, the answer huge, the AI's one-line reason, the other nine answers as a credits block, and a small photo credit. Stories also carry a 2-3 sentence explanation and a short quote from the user's earlier chats; the carousel ends with a slide "How <AI> got there". People post them as a series in stories or as a carousel.

**Do the whole job without asking.** The user should be able to say "go" and get finished posters. Make every choice yourself (photos, crops, missing reasons, search words), then list the choices in one line at the end so they can change any of them. Ask only when there are no answers at all and you know nothing about the user.

What works (learned from real use): a single strong photo beats a collage, and the photo must be chosen by looking at it. Keyword search alone returns a helicopter, a roller coaster and a film poster for "Wolf". This skill does the cheap part (search, filter, rank) in code and spends Claude's eyes on one small board.

## 1. Get the answers

If the user already has a list (pasted from any AI, a screenshot, a JSON block), use it as it is. Keep their spelling and keep the AI's reasons word for word. Never write quotes yourself: a quote must come from the user's own AI or their own texts.

If not, get them the shortest way for where you are running. Never send the user to a file to copy a prompt.

- **You are the user's own chat assistant and remember their chats** (ChatGPT, Claude or Gemini in the app, with memory on). Then you *are* the AI the trend asks, so answer the ten questions yourself, with nothing for the user to copy. Read the free-mode prompt in `references/prompt.md` and follow it exactly: answers from memory only, a "hinweis" when you know too little, the privacy list, moments of at most 20 words and paraphrased unless you remember the actual sentence. Set `ki` to your own name ("ChatGPT"). If memory is off or nearly empty, say so in one line and where to turn it on (`references/prompt.md`, "Turn memory on"), or ask 3-4 light questions (what they did this year, what they love, a place they'd move to) and say that the answers rest on those.
- **You are a coding agent without their chat history** (Claude Code, Codex, Cursor, Gemini CLI). The answers have to come from their chat app. Run
  `python3 scripts/ask.py open --ai chatgpt --lang de` (use the AI and language they named; default ChatGPT and their language). It puts the prompt in the clipboard and opens the chat with the prompt already filled in (ChatGPT, Claude, Perplexity; Gemini, Copilot, Grok, Le Chat and Meta AI open with the prompt ready to paste). Pass on the two lines it prints: send the prompt, press "Copy" under the reply, say "done".
  When they say done, run `python3 scripts/ask.py read`. It takes the reply from the clipboard (code fences, text around the JSON, German or English keys and missing fields are all fine) and saves the AI's JSON word for word as `answers.json`. If the clipboard holds something else it says so; then ask them to press "Copy" again or to paste the reply into the chat.
- **No browser or clipboard** (a remote sandbox, `ask.py open` prints `opened=False copied=False`): put the prompt from `python3 scripts/ask.py open --print` in your reply as one code block, so a single tap copies it, and ask them to paste the reply back.

Save the answers as `answers.json`, and complete it yourself so every poster gets everything:
- **reasons:** every answer needs one short sentence (max. 15 words) on why it fits. Write missing ones in the user's language, warm and specific, and say in the hand-over which ones you wrote.
- **search:** for every answer, 2-4 concrete English words for a photo that *feels* like the answer: what is in the picture, plus light or weather. Film and song: never the title, a scene that evokes it (*Interstellar* → "milky way desert night"; *Midnight City* → "city lights night skyline"). Abstract answers get a scene ("Fresh start" → "sunrise mountain road"; "Cedarwood" → "cedar forest mist"). A colour needs a scene that the colour fills ("Electric blue" → "blue neon tunnel night", "Sage green" → "eucalyptus leaves mist"), because the colour word alone finds green leaves and paint charts. Drinks and food need a place and light ("espresso bar morning light"), or Commons returns product shots on white.

```json
{"answers": {"film": "Interstellar", "animal": "Wolf", "weather": "Summer storm", "colour": "Electric blue",
             "scent": "Cedarwood", "city": "Copenhagen", "song": "Midnight City", "season": "Spring",
             "drink": "Espresso", "word": "Fresh start"},
 "reasons": {"animal": "Independent and driven, yet close to your people."},
 "explanations": {"animal": "Two or three sentences on what in the chats this rests on."},
 "moments": {"animal": "A short moment from earlier chats, at most 20 words."},
 "search": {"film": "milky way desert night", "animal": "grey wolf snow", "...": "..."},
 "ki": "Claude", "handle": "@theirhandle", "lang": "en"}
```

German keys (`antworten`, `gruende`, `tier`, `wetter`, `farbe`, `duft`, `stadt`, `jahreszeit`, `getraenk`, `wort`) work too. Then the poster uses German labels ("MEIN TIER LAUT CHATGPT"). Set `lang` to match the user's language. Leave `handle` empty if they did not give one. `ki` is the assistant's name as it should appear ("ACCORDING TO CLAUDE"); without it the poster says ChatGPT, as in 1.x. The year defaults to the current year.

### Quotes and privacy (do this every time there are `moments`)

The posters are public. Before you render, show the user **every quote** (`python3 scripts/series.py series.json --check-quotes` prints them and renders nothing). Quotes are cut to 20 words. Quotes that hit the warning list (health, money, relationships, family, addresses, work, religion, politics) are held back unless the user approves them by category in `series.json`: `"quotes_ok": ["city"]`. Do not approve them yourself, and do not stop for it: render with the held-back quotes left out, then list them in the hand-over so the user can approve a category and you re-render with `--keep`. `--no-quotes` (or `"quotes": false`) leaves out every quote everywhere: posters, caption, report and `quotes.txt`.

### Stable mode (same profile, same answers)

If the user wants answers that do not change from run to run, use the stable mode instead of free answers:
1. The user pastes prompt A from `references/prompt.md` into their AI (ideally three times, in new chats). It returns ten trait scores from 1 to 5.
2. `python3 scripts/stable.py profile-1.json profile-2.json profile-3.json --lang en --out answers.json --profile-out profil.json` takes the median per trait and picks each answer from the fixed catalogue in `assets/katalog/v1/` (nearest archetype, then nearest item; no LLM, no randomness). It prints the catalogue id. Keep `profil.json`.
3. Next time pass `--frozen profil.json`: it prints "Gleiches Profil = gleiches Ergebnis." or which traits changed and what that changes; the frozen answers stay unless `--update` is given.
4. The user pastes prompt B (with the answers filled in) into their AI for reasons, explanations and moments. Merge them into `answers.json` and continue with step 2 below. Stable-mode answers come from the catalogue, so `go.py` already knows their Wikidata items.

Be honest with the user: chat apps do not let anyone set temperature or a seed, and memory itself changes, so the scores vary between runs. The median and the catalogue boundaries dampen that; only the frozen profile is fully repeatable.


## 2. Photos: one look for all ten answers

```bash
python3 scripts/go.py answers.json --plan
```

For every answer it searches Wikimedia Commons (free licences only, one request at a time). Your search words go first. Where the answer is a real thing with a Wikidata item (an animal, a city, a weather, a season, a drink) it also searches by the Commons *depicts* statement, so "Wolf" finds the animal and not the helicopter, the roller coaster or the 1925 film poster that share the name. Files whose title or categories say poster, scan, map, logo, artwork or statue are dropped before anyone looks, and the rest is ranked (depicts match, Quality image, big enough for the story crop, portrait).

It writes `work/board.jpg`: one row per answer, its best four photos, 1,320 image tokens for all ten. **Open it once and look at every row.** `work/picks.json` already holds 0 (the first photo) for every answer. Change a number only where the first photo is wrong:
- it must show the real subject, or for abstract answers the mood (scent "Cedarwood" → misty forest in warm light);
- atmosphere beats documentation: light, weather, depth; no flat midday tourist shots or catalogue photos on white;
- no recognisable faces, no logos, no readable brand names;
- it must survive a tall crop: portrait, or the subject near the centre and in the upper half (the bottom 40 % is darkened for text).

If a whole row is wrong, change that answer's words under `search`, delete `work/<category>/` and run `--plan` again. Do not open the per-search contact sheets (`find_photo.py search` still writes one, 2,300 tokens each); the board replaces them.

## 3. Render

```bash
python3 scripts/go.py answers.json --out posters/
```

It downloads the picks with author and licence (up to 3840 px, sharp even for a story crop) and renders:
- `posters/feed/00-cover.jpg` … `10-word.jpg`, `11-summary.jpg`: the carousel, cover first, closing with "How <AI> got there";
- `posters/story/01-film.jpg` …: one story per answer; when explanation and quote would cover too much of the photo, the rest moves to `01-film-why.jpg`;
- `posters/story.html`: the whole series as one page to tap through like a Wrapped story (cover, a quiz, every story poster full screen, then all answers with "save stories", "save feed carousel" and "copy post text"). It plays the posters above, so it looks exactly like them; everything is inside the file, it needs no network and opens in any browser. `go.py` opens it at the end (`--no-open` to skip). Never Read it: it is about 10 MB of embedded images;
- `posters/review.jpg`: every post and story small, side by side, for the last check (about 1,100 image tokens);
- `posters/caption.txt` with the credit block, `posters/quotes.txt`, `posters/report.json` (crop, enlargement, contrast fixes, warnings), and the full-size `sheet-feed.jpg` / `sheet-story.jpg`.

All images are 1080 px wide sRGB JPEGs (quality 95, no chroma subsampling), the size Instagram shows. The renderer keeps text readable on its own: it measures the photo behind the text and darkens only that band until the contrast holds, and story text stays out of the zones Instagram covers. Add `"tall"` to `--formats` for 3:4.

## 4. Last check

Open `posters/review.jpg` and read `report.json`. Fix a poster only when:
- the subject is cut or hidden behind the title: set `"focus": "0.35,0.5"` (x and y from 0 to 1) for that photo in `work/series.json` and run `python3 scripts/series.py work/series.json --out posters/`. Only if you are unsure where, `poster.py --preview-crops` shows six crops;
- the enlargement in `report.json` is above 1.25 (soft photo): pick another number in `picks.json`, delete `work/photos/<category>.jpg`, run `go.py … --keep`.
Open the full-size `sheet-feed.jpg` only if `review.jpg` leaves a doubt.

## 5. Hand over

Name `posters/story.html` first: it is the thing to open, watch and save from (on a phone the save buttons go straight to the share sheet, so to Instagram or Photos). In claude.ai or ChatGPT, hand over that one file. Then give the folders, paste `caption.txt` into your reply and add one line with your choices ("Photos: wolf in snow, Nyhavn at dusk …; reasons for colour and drink written by me"), plus any held-back quotes. Tell them to post the feed folder as one carousel in file order. CC BY and CC BY-SA require naming author, licence and source; the caption block is what makes that complete.

## Rules

- **Films and songs:** no stills, posters, logos, album covers or photos of the artist; they are copyrighted and the user would be posting them. `go.py` never uses depicts search for them. If the user insists on real film stills, point them to the web tool (`poster.html`, style "Raster", their own free TMDB key) for their personal post; do not fetch them yourself.
- **Own photos win.** If the user sends one, use it: add `{"file": "...", "credit": "Photo: their name"}` for that category in `work/series.json`.
- **Commons, one request at a time.** Never start several runs in parallel: Wikimedia blocks bursts, and a blocked request looks like an empty result.
- **No network** (ChatGPT's and some other sandboxes): the scripts cannot reach Commons. Render without photos (a calm dark poster) rather than wait, and say in the hand-over that they can upload one photo per answer for a re-render (used as own photos above) or open to `poster.html` (https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/poster.html), which finds the photos in their browser.

## Why it is built this way

Picking by eye is what makes the series good, and it is the only step that costs image tokens (one per 28 × 28 pixel patch), which stay in the conversation and are re-read on every later turn. Version 1 showed one 24-photo sheet per answer plus two full-size series sheets: about 28,000 image tokens per series. Filtering by metadata first and showing the survivors small and together brings that to about 2,500 (board 1,320 plus review 1,139), and still about 4,900 with one correction round. Measured on real answers in `docs/messung-2026-12-15/` of the repository: without search words the first photo was right in 8 of 10 rows instead of 6; with good search words both ways got 6 of 10, which is why you still look at the board.

## Files

- `scripts/ask.py`: `open` brings the prompt to the user's AI (link with the prompt filled in, plus clipboard), `read` saves the reply from the clipboard as `answers.json`.
- `scripts/go.py`: answers in, series out (`--plan` for the board, then render).
- `scripts/series.py` renders a series from `series.json`: carousel, stories, sheets, caption, report.
- `scripts/poster.py` renders one poster; `--preview-crops` shows crop options (Pillow; numpy optional, for auto-crop).
- `scripts/find_photo.py`: Commons search with noise filter, depicts search, board, download with credit.
- `scripts/answers.py` reads any AI reply (tolerant JSON parser), cuts quotes to 20 words and flags sensitive ones.
- `scripts/stable.py` stable mode: profile → fixed catalogue, freeze, diff, and `--measure` for the stability numbers.
- `assets/katalog/v1/` the versioned catalogues (gzip JSON, sha256 in `manifest.json`), built from Wikidata (CC0).
- `references/prompt.md` holds the prompts for any AI (German and English), with memory settings per app.
- `assets/fonts/`: Archivo, Anton, Bricolage Grotesque, Instrument Serif, Inter (SIL OFL 1.1).
