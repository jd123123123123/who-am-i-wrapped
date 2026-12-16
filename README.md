# Who am I? Wrapped

**Ask your AI who you are. Get your year as a story to tap through, and ten posters to post.**

Works with ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI and Le Chat, and without any AI memory too.

[![test](https://github.com/jd123123123123/who-am-i-wrapped/actions/workflows/test.yml/badge.svg)](https://github.com/jd123123123123/who-am-i-wrapped/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/jd123123123123/who-am-i-wrapped)](https://github.com/jd123123123123/who-am-i-wrapped/releases/latest)
[![license](https://img.shields.io/badge/code-MIT-informational)](LICENSE)

```bash
npx skills add jd123123123123/who-am-i-wrapped
```

Then tell Claude *"make my who-am-I posters with ChatGPT"*. It opens ChatGPT with the prompt already typed in (Claude and Perplexity work the same way, other apps get it in the clipboard). You press send, press **Copy** under the reply and say "done". Your story opens in the browser: tap through it, then save the stories or the feed carousel straight to your phone. The posters also land in `posters/`.

![The story page: cover, quiz, one poster per answer, then save and share](examples/story.jpg)

**No terminal?** Open [`poster.html`](https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/poster.html) in your browser, or upload the [skill zip](https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/who-am-i-wrapped.zip) to Claude.

![Left: the AI's one-word answers. Right: the Instagram posters made from them](examples/hero.jpg)

You ask your AI ten questions about yourself, and it answers each from what it remembers about you: which film, animal, weather, colour, scent, city, song, season and drink you are, plus your word of the year. This skill turns those answers into a series of posters. Each poster has one real, openly licensed photo, the answer in big type, the AI's reason, and the other nine answers set like film credits. The poster names the AI that answered: "MY ANIMAL ACCORDING TO CLAUDE".

Since 2.0 the AI also says **why**: a 2-3 sentence explanation and one short moment from your earlier chats per answer. Stories show both; the feed stays calm with the reason and a short quote; the carousel ends with a slide "How Claude got there".

**Ten answers in, 22 Instagram-ready images out:** a carousel with a cover, ten posters and the closing slide, plus ten stories and a caption with every photo credit.

## Try it

Once the skill is installed, paste your answers and ask:

> Here's what ChatGPT said about me: Film Interstellar, Animal Wolf, Weather Summer storm, Colour Electric blue, Scent Cedarwood, City Copenhagen, Song Midnight City, Season Spring, Drink Espresso, Word Fresh start. Make me the Instagram carousel and stories. My handle is @yourname.

Don't have answers yet? [`PROMPT.en.md`](PROMPT.en.md) ([Deutsch](PROMPT.md)) has the prompts for every AI, where each app keeps its memory setting, and a fallback for an AI without memory (paste 5 to 10 of your own texts). The reply can be pasted as it is: code fences, text around the JSON, German or English keys and missing fields are all fine.

The assistant then:

1. finds a free photo for each answer on Wikimedia Commons;
2. looks at a contact sheet and picks by eye, because a search for "wolf" also returns boats named Wolf;
3. checks the crop of every photo;
4. renders the series;
5. hands you the folders and a caption block to paste.

<p align="center"><img src="examples/carousel.gif" width="432" alt="The example carousel: cover, then one poster per answer"></p>

## Install

| Where | How |
|---|---|
| **Claude Code, Codex, Cursor and others** | `npx skills add jd123123123123/who-am-i-wrapped` (add `-g` to install it for all projects) |
| **Claude Code plugin** | `/plugin install who-am-i-wrapped --marketplace jd123123123123/who-am-i-wrapped` |
| **Claude** (claude.ai, desktop app) | Download [`who-am-i-wrapped.zip`](https://github.com/jd123123123123/who-am-i-wrapped/releases/latest/download/who-am-i-wrapped.zip) and upload it under Settings → Capabilities → Skills ([help](https://support.claude.com/en/articles/12512180-using-skills-in-claude)) |
| **ChatGPT** Business, Enterprise, Edu | Upload the same zip where your workspace manages skills ([help](https://help.openai.com/en/articles/20001066)). Then just say "make my who-am-I posters": ChatGPT answers from its own memory, nothing to copy. Its sandbox has no internet, so upload a photo per answer or let `poster.html` find them. |
| **ChatGPT** Free, Plus | Use `poster.html`. Custom GPTs were retired on 11 Dec 2026; for a reusable set-up use a ChatGPT Project with the text in [`assistants/README.md`](assistants/README.md) |
| **Gemini Gem, Claude Project** | Instruction texts to copy in [`assistants/README.md`](assistants/README.md) |
| **Anywhere else** | Copy `skills/who-am-i-wrapped/` into your agent's skills folder. Needs Python 3.9+ and Pillow; numpy is optional and only used for auto-crop. |

The skill follows the [Agent Skills](https://agentskills.io) format. Checked on 14 Dec 2026: `npx skills add <path> -p -a claude-code codex cursor gemini-cli` installs it to `.agents/skills/who-am-i-wrapped` (read by Codex, Cursor and Gemini CLI) and links it into `.claude/skills/` for Claude Code. The scripts are tested with pytest. Inside Codex, Cursor and Gemini CLI the skill lands in the folder their docs name, but I have not run it there.

If `pip install` fails with "externally-managed-environment" (Homebrew Python, Debian, Ubuntu), use a virtual environment: `python3 -m venv .venv && .venv/bin/pip install pillow numpy`.

## What you get

```
posters/
  feed/00-cover.jpg … 10-word.jpg   carousel, post in this order (4:5, 1080×1350)
  feed/11-summary.jpg               closing slide: "How <AI> got there"
  story/01-film.jpg …               one story per answer (9:16, 1080×1920)
  story/01-film-why.jpg             only when the text would cover the photo: explanation + quote as the next story
  quotes.txt                        every quote as shown, for a last check
  sheet-feed.jpg, sheet-story.jpg   the whole series at a glance
  caption.txt                       caption plus the credit block CC BY / BY-SA require
  report.json                       crop, sharpness and contrast per poster
```

Add `"tall"` to `formats` for 3:4 (1080×1440), which fills the new profile grid. The example series in [`examples/`](examples/) is rebuilt from the original photos with `bash examples/make-demo.sh`.

## Quotes and privacy

The quotes come from your own chats, and the posters are public. So:

- **The prompt** tells the AI to quote nothing about health, money, relationships or family, other people's names, work, addresses, religion, politics or sexuality, to keep quotes to 20 words, and to paraphrase when in doubt. It also forbids invented quotes.
- **You see every quote before anything is rendered.** The web tool lists them with a checkbox each; the skill prints them with the photo board (`go.py --plan`, or `series.py --check-quotes`) and writes `quotes.txt`.
- **Personal data is blocked.** Before anything is rendered, the skill removes e-mail addresses, phone numbers, API keys and tokens, IBANs and card numbers (Luhn-checked) from answers, reasons, explanations and quotes. A quote that contains one is left out and cannot be approved; messages and `report.json` show only a masked value.
- **A warning list** holds back quotes that mention such topics until you tick them (web tool) or name them in `"quotes_ok"` (skill). It is a word list, not a judge: read every quote yourself.
- **"Zitate weglassen" / `--no-quotes`** removes every quote everywhere: posters, caption, report and `quotes.txt`. Tests check that the result is the same as having no quotes at all.
- Longer quotes are cut to 20 words with "…".

The example data in `examples/demo-v2.json` is **fictional**, marked as such in the file and with a "FICTIONAL EXAMPLE" tag on the posters. No real chats were quoted.

## Stable mode: same profile, same answers

Ask twice and a free answer may change. Stable mode separates judging from choosing:

1. **Prompt A**: the AI rates you on ten fixed traits (curiosity, pace, energy, head↔heart, alone↔social, risk, cool↔warm, structure↔spontaneous, nature↔city, serious↔playful), each 1-5 with one evidence sentence. Run it three times in new chats; the median per trait is used.
2. **Code picks** every answer from a fixed, versioned catalogue built from Wikidata: first the nearest of 8-16 archetypes per category, then the nearest item inside it, with a small popularity bonus; on a tie the better-known item wins, then the alphabet. Same profile, same answers, in the browser and in Python (a test compares both over 1,000 profiles).
3. **Freeze** the profile (`profil.json`, or in the browser). Next time you get "same profile, same result", or exactly what changed: "Curiosity went up from 4 to 5 → Film changes from X to Y".
4. **Prompt B**: the AI writes reasons, explanations and quotes for the answers that are now fixed.

To be honest: chat apps do not let you set temperature or a seed, and their memory changes over time, so the trait scores still vary between runs. The median and the archetype boundaries dampen that (numbers in [`skills/who-am-i-wrapped/assets/katalog/stabilitaet-v1.json`](skills/who-am-i-wrapped/assets/katalog/stabilitaet-v1.json)); only a frozen profile is fully repeatable. The catalogue version is printed in the caption and the report.

| Category | Entries (target) | Types | Reachable | Same type / same answer after ±1 on a trait that counts, with hysteresis | without hysteresis | gzip |
|---|---|---|---|---|---|---|
| film | 5,961 (≥ 5,000) | 16 | 773 | 91 % / 90 % | 73 % / 23 % | 144 KB |
| animal | 3,543 (≥ 2,000) | 16 | 178 | 88 % / 86 % | 71 % / 45 % | 71 KB |
| weather | 155 (≥ 100) | 12 | 86 | 96 % / 95 % | 72 % / 50 % | 3 KB |
| colour | 919 (≥ 1,000) ⚠ | 16 | 167 | 95 % / 94 % | 68 % / 44 % | 19 KB |
| scent | 698 (≥ 500) | 14 | 228 | 92 % / 91 % | 69 % / 42 % | 15 KB |
| city | 2,713 (≥ 2,000) | 16 | 175 | 95 % / 95 % | 67 % / 44 % | 39 KB |
| song | 6,245 (≥ 5,000) | 16 | 210 | 91 % / 90 % | 71 % / 44 % | 140 KB |
| season | 48 (≥ 48) | 8 | 39 | 94 % / 93 % | 71 % / 58 % | 2 KB |
| drink | 1,554 (≥ 500) | 14 | 151 | 91 % / 90 % | 72 % / 49 % | 29 KB |
| word | 2,108 (≥ 2,000) | 16 | 531 | 91 % / 90 % | 66 % / 30 % | 38 KB |

Catalogue `v1-371e9f70`: 23,944 entries, 499 KB gzip. Measured over 1,000 random profiles (seed 1), one trait moved by one step. Average over all categories: same answer 91 % with hysteresis vs. 43 % without when the trait counts for the category; 96 % vs. 71 % for any of the ten traits.

- "Reachable" counts the answers that at least one of the 3,125 combinations of a category's five traits produces. The rest is in the catalogue but can never be picked: with five traits on a 1–5 scale there are only 3,125 profiles per category, and ties go to the better-known item. So in practice the answers come from the 2,538 reachable entries, which are the recognisable ones. More reachable answers would need more traits or a finer scale.
- ⚠ Colour is short of the target (919 of 1,000): Wikidata has no more named colours with a hex value and a usable label.
- Animals: butterflies and beetles are missing (their Wikidata queries timed out).
- Trait values come from two sources on different scales: metadata rules (spread into fifths per category) and a one-off LLM rating of the ~300 best-known items per category (absolute 1–5). Weather, season and word are LLM only.

## Made for Instagram

- **Exact sizes, colour that survives the upload.** Images are 1080 px wide sRGB JPEGs at quality 95 with full colour resolution, the size Instagram shows. Photos in Display P3 or Adobe RGB are converted to sRGB first.
- **Text you can read on any photo.** The renderer measures the photo behind the text and darkens only that band until the contrast holds. It does this on snow, sky and white walls too, and tests check it with a pure white photo.
- **Nothing under the app's own UI.** Story text stays clear of the profile row at the top and the reply field at the bottom.
- **Sharp photos.** Photos are downloaded at up to 3840 px. A poster that would have to enlarge its photo more than 1.25× is flagged in the report.
- **The same result every time.** One `series.json` describes the series, and the same file gives byte-identical images. Even the film grain is seeded.
- **Crops chosen by eye.** `--preview-crops` lays out six crop options with the text zone shaded, so picking the right one takes seconds.

## Photos chosen by eye, for 2,500 image tokens

The photo is what makes a poster, and a keyword search for "Wolf" on Commons also returns a roller coaster, a 1925 film poster and a US Air Force helicopter. So an AI has to look. Looking costs image tokens (one per 28 × 28 pixel patch), and they stay in the conversation for every later turn. Version 1 showed one 24-photo contact sheet per answer plus two full-size overview sheets at the end: about 28,000 image tokens per series. Version 2.1:

1. **Filter before anyone looks.** Files whose title or Commons categories say poster, scan, map, logo, artwork, statue or satellite image are dropped, and for animals, weather and seasons also vehicles, rides and teams that borrowed the name. 22 to 30 files per series in our measurement.
2. **Depicts as a safety net.** Answers with a Wikidata item (bundled catalogue first, else a Wikidata search checked against the category) also search Commons by the *depicts* statement. The agent's own search words go first: when they are good they beat depicts (Copenhagen: Nyhavn instead of a weather vane).
3. **One board.** `go.py --plan` draws the best four photos per answer, one row each: 1,320 image tokens for all ten. `picks.json` holds the default pick; the agent changes only wrong rows.
4. **One review.** After rendering, `posters/review.jpg` shows every post and story small: 1,139 image tokens instead of 6,499 for the two full-size sheets.

Measured again with 3.2.0 on 16 Dec 2026: board 1,320 + review 1,139 = 2,459 image tokens.

**And few words.** Since 3.2.0 `SKILL.md` is 8.0 KB (was 14.3 KB), and the scripts end with a `NEXT:` block that names the image to look at and the exact next command. A normal run makes the model read about 10 KB of text (≈ 2.5k tokens, was 28 KB ≈ 7.0k) in 5 tool calls (was 7). An assistant answering from its own memory reads a 2.4 KB prompt instead of 22 KB. Same answers and photos through both versions: [docs/messung-2026-12-16](docs/messung-2026-12-16/README.md).

Measured on one real set of answers with a blind judge: without search words the first photo was right in 8 of 10 rows (1.x: 6); with good search words both got 6 of 10, which is why the agent still looks. Numbers, boards and method: [docs/messung-2026-12-15](docs/messung-2026-12-15/README.md), `tools/fotos_messen.py`.

## Commands

```bash
pip install pillow numpy
cd skills/who-am-i-wrapped/scripts

python3 go.py answers.json --plan                                         # search all answers, filter, rank: work/board.jpg + work/picks.json
python3 go.py answers.json --out posters/                                 # download the picks, render, posters/review.jpg
python3 find_photo.py search "wolf snow forest" --out work/animal          # one answer: candidates + numbered contact sheet
python3 find_photo.py get work/animal/candidates.json 4 --name animal --out work/photos
python3 poster.py --answers answers.json --category animal --photo work/photos/animal.jpg --preview-crops --out work/crops
python3 series.py series.json --check-quotes                              # list every quote first, render nothing
python3 series.py series.json --out posters/                               # everything, in one go (--no-quotes: without quotes)
python3 stable.py a.json b.json c.json --out answers.json --profile-out profil.json   # stable mode
```

`series.json`:

```json
{"answers": "answers.json",
 "formats": ["feed", "story"],
 "photos": {"animal": {"file": "work/photos/animal.jpg", "focus": "0.35,0.5"},
            "city":   {"file": "my-own-photo.jpg", "credit": "Photo: me"}}}
```

Categories: `film animal weather colour scent city song season drink word`. German keys (`tier`, `wetter`, `stadt` …) work too and switch the labels to German.

## One prompt, one link (web page)

[`web/`](web/) is a static page for phones: copy one prompt, send it to your AI, and the AI replies with a single link back to the page. Tap it and the posters are there.

- **Your answers never leave your device.** They live in the part of the link after `#`, which browsers do not send to any server. The page has no server storage, no tracking and no third-party scripts, and a strict Content Security Policy. It loads its own files, the preselected photos from `upload.wikimedia.org`, and, only if you press "Search photos", the Wikimedia Commons search with that one answer word.
- **Link format:** `<page>#v=1&ki=Claude&l=en&fi=Interstellar&ti=Wolf&…&gfi=<reason>&ende=1`. Short keys `fi ti we fa du st so ja ge wo` for the ten answers, `g` + key for a reason, `p=` ten digits for the stable-mode profile. A link without the closing `ende=1` was cut off, and the page says so. Links the page builds itself (for sharing and comparing) also carry an FNV-1a checksum `c=`; an AI cannot compute one reliably, so for its links `ende=1` is the check.
- **Stable mode:** the AI only sends `p=` and the page picks the answers from the catalogue. Prompt B asks for reasons and keeps the answers.
- **More text:** explanations and quotes come in a separate JSON block that you paste into "Paste more text", then check the quotes (or leave them out) before sharing.
- **Photos:** one hand-picked, openly licensed Commons photo per stable-mode type and category (`web/fotos.json`, made with `tools/fotos_bauen.py` after looking at contact sheets). In free mode the page uses one mood photo per category, or searches Commons for your answer on request.
- **Sharing:** "Share" hands all images and the caption (with photo credits) to your phone's share sheet; without file sharing you get a ZIP. "Compare with a friend" puts two links side by side and lists what you have in common, without any AI.
- **Open buttons:** they copy the prompt, then open the app. None of the AI apps documents a prefilled-prompt link (checked 14 Dec 2026); ChatGPT's `?q=` is community-reported to work and is used best effort.

**Self-hosting in one line:** put the `web/` folder on any static host and set your address in `web/config.js`. For GitHub Pages, branch deploys only serve `/` or `/docs`, so either use a Pages workflow with `actions/upload-pages-artifact` and `path: web`, or copy `web/` into a `gh-pages` branch. No build step. `python3 tools/build.py` refreshes the copies of the engine, fonts and catalogue in `web/`.

## The web tool (single file)

[`poster.html`](poster.html) is a single file with no server and no tracking. It has the same Foto style plus five more (Raster, Karte, Beleg, Kino, Stapel) and two for the new text: Warum (explanation and quote as a story) and Belege ("How <AI> got there").

1. Paste your AI's reply (as it is) or type the answers. Enter the AI's name. Check the quotes, or tick "Zitate weglassen".
   For stable mode press **Stabil**, paste one to three replies to prompt A, and the page picks the answers from the built-in catalogue.
2. Press **Bilder suchen** to fetch free photos, or upload your own.
3. Tap the poster to swap the photo, then download.

Your answers never leave the browser.

## Photos, films and rights

- **Photos.** Only CC0, public domain, CC BY and CC BY-SA. Every poster carries a small credit, and `caption.txt` has the full one (author, licence, source, what was changed). Paste it into your caption. A poster made from a CC BY-SA photo is an adaptation, so it is shared under CC BY-SA 4.0; the caption, `story.html` and `report.json` say which posters that is.
- **Films and songs.** Stills, posters, logos, album covers and photos of the artist belong to their owners. The skill uses a free photo that evokes the film instead (*Interstellar* → the Milky Way over mountains). The web tool's Raster style can load film stills with your own free [TMDB](https://www.themoviedb.org/settings/api) key, for your own post only.
- **Examples.** The images in `examples/` are made from CC BY-SA photos (see [CREDITS.md](CREDITS.md)) and are not covered by the MIT licence.

## Development

```bash
pip install pillow numpy pytest playwright && playwright install chromium webkit
python -m pytest tests            # skill scripts, offline
python tools/build.py             # src/ + fonts → poster.html
python tools/test_foto.py         # Foto style in Chromium and WebKit, incl. readability on a white photo
python tools/test_template.py     # every style, download = engine, pixel for pixel
python tools/test_film.py         # Raster style with mocked TMDB / Openverse / Pexels / Unsplash
python tools/package_skill.py     # → dist/who-am-i-wrapped.zip
python tools/katalog_bauen.py holen|bauen|messen   # rebuild the catalogues from Wikidata (see CREDITS.md)
```

- **Web tool.** `src/engine.js` draws every style onto a `<canvas>`.
- **Skill.** `skills/who-am-i-wrapped/scripts/poster.py` renders the Foto style with Pillow, so it runs in sandboxes that have no browser. Both renderers share layout, safe zones and the readability floor.
- **CI.** Runs everything on every branch push and pull request. A `v*` tag runs the same test workflow again and publishes the release (zip and `poster.html`) only when it passes. `tools/test_template.py` compares downloads pixel for pixel; WebKit may differ in a handful of anti-aliased pixels (see the comment in the test), everything else must match exactly.

## License

Code: [MIT](LICENSE). Fonts (Archivo, Anton, Bricolage Grotesque, Instrument Serif, Inter, Space Mono): SIL Open Font License 1.1, see [NOTICE](NOTICE) and `fonts/OFL-*.txt`. Example photos: see [CREDITS.md](CREDITS.md). This product uses the TMDB API but is not endorsed or certified by TMDB. Catalogue data: [Wikidata](https://www.wikidata.org) (CC0). Not affiliated with OpenAI, Anthropic, Google or any other AI provider.

**Deutsch:** [README.de.md](README.de.md)
