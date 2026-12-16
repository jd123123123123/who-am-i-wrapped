# Changelog


## 3.2.0 (2026-12-16)

Leaner, safer and only released when every test passes. Measured on the same answers and photos as 3.1.2 (`docs/messung-2026-12-16/`).

- **Fewer tokens, fewer steps.** `SKILL.md` 14.3 → 8.0 KB. The scripts now end with a `NEXT:` block that names the image to look at and the exact next command, so the last-check rules live in the output and appear only when they apply. `go.py --plan` prints every quote (no separate `--check-quotes` call); the render prints a short check list from `report.json` (soft photos, missing reasons, held-back quotes, CC BY-SA posters, the fix commands) instead of a file list, so the agent no longer reads `report.json`. Text the model reads in a normal run: 27,988 → 10,176 bytes (≈ 7.0k → 2.5k tokens); tool calls 7 → 5. Image tokens unchanged at 2,459 (board 1,320 + review 1,139, measured again).
- **Memory path 22 KB → 2.4 KB.** `references/prompt.md` is split into `prompt.en.md` and `prompt.de.md`, and an assistant answering from its own memory gets only the free-mode prompt from `ask.py open --print`.
- **Modern frontmatter.** Script paths use `${CLAUDE_SKILL_DIR}` (with a fallback sentence for claude.ai, ChatGPT and other agents), `allowed-tools` pre-approves exactly the five script commands, `argument-hint` shows what the skill takes. The claude.ai zip leaves `argument-hint` out, because uploads reject keys they do not know. Quote approvals now go into `answers.json` (`"quotes_ok"`) or `go.py --quotes-ok` and survive a re-render.
- **Personal data blocked.** E-mail addresses, phone numbers, API keys and tokens, IBANs and card numbers (Luhn-checked) are removed from answers, reasons, explanations and quotes before the first poster is rendered, also for re-renders from `series.json`. Approving a category cannot unlock them; messages and `report.json` show only masked values.
- **Licences.** `LICENSE` is the plain MIT text again (GitHub showed "Other"); the font note moved to `NOTICE`, which names all six families. Posters made from CC BY-SA photos are marked as shared under CC BY-SA 4.0 in the caption, `story.html` and `report.json`, and the caption notes the changes made to the photos. The Commons User-Agent carries the real version.
- **Release gate.** `release.yml` runs the full test workflow and publishes only when it passes (3.1.2 was released while its tag run was red). The red tag run of 3.1.2 was a WebKit-only pixel difference in `tools/test_template.py`: 3 anti-aliased pixels (difference 6 of 255) in the first render right after the style switch, in 4 of 15 CI rounds; the test now waits two frames before clicking and allows at most 16 such pixels in WebKit (Chromium stays exact). Details in the test.

## 3.1.2 (2026-12-15)

SKILL.md is 12 % smaller (16.2 → 14.3 KB, read on every call): stable mode and the background moved to `references/stable-mode.md`, read only when needed. docs/vergleich-andere-skills-2026-12-15.md now measures the build against claude-wrapped.

## 3.1.1 (2026-12-15)

Posters end with the ten answers: the footer line (question and handle) is gone.

## 3.1.0 (2026-12-15)

A more finished, printed look, same layout:

- **Type spacing.** Label, footer and the ten-answer credits are set smaller with wider tracking, more air between the rows, and a thin hairline between the reason and the credits.
- **Balanced lines.** Centred text breaks into lines of about equal length, so no single word hangs on the last line.
- **Photo grade.** A soft S-curve, a touch more colour and a quiet vignette on every photo, the same for the whole series; the shade fades in eased, without a visible edge.
- **Calm ground behind text.** Besides the brightness floor, the code now measures fine detail (roofs, leaves) behind the text block and settles it with a deeper soft shade.
- **Frames cut off.** Scans and photos with a plain border (coloured stripes at the edges) are trimmed before cropping; a clear sky stays.
- **No footer line.** The "ask ChatGPT: who am I?" line and the handle under the credits are gone; the poster ends with the ten answers.
- **Sharper export.** A light unsharp mask after the 2x to 1080 px downscale keeps type and fur crisp.

## 3.0.0 (2026-12-15)

New name and a new home: **who-am-i-wrapped** (was who-am-i-poster, whose repository is retired).

- **A story page to tap through.** Every run now also writes `posters/story.html`: one file that plays the series like a Wrapped story. Cover, a quick quiz ("Which animal are you, says ChatGPT?"), every story poster full screen with progress bars (tap right/left, hold to pause, arrow keys), then all ten answers, "save stories" and "save feed carousel" (share sheet on phones, ZIP on computers), the post text to copy and the photo credits. It shows the rendered posters themselves, so the design stays exactly the posters'. Images, fonts and script are inside the file: no network, no server, any browser, the same from Claude Code, claude.ai or ChatGPT. `go.py` opens it at the end (`--no-open`, `series.py --no-html`).
- Built from the checked data after rendering: a held-back quote never reaches the page. Browser test `tools/test_story.py` (slides, quiz, tapping, both ZIPs, no CSP errors, no outside requests).

- **No prompt to copy.** `scripts/ask.py open --ai chatgpt` puts the prompt in the clipboard and opens the chat with it already typed in (ChatGPT, Claude and Perplexity via `?q=`; Gemini, Copilot, Grok, Le Chat and Meta AI open with the prompt ready to paste). `ask.py read` takes the reply from the clipboard and saves the AI's JSON word for word as `answers.json`. The user sends, presses Copy and says "done"; SKILL.md no longer sends anyone to `PROMPT.md`.
- **Inside ChatGPT, Claude or Gemini the skill answers itself.** When it runs in the user's own chat app with memory, it answers the ten questions from that memory under the prompt's rules (privacy list, 20-word moments, no invented quotes) instead of handing out a prompt. Without browser or clipboard the prompt comes as one code block in the reply. Without network it renders and offers own photos or `poster.html` in the hand-over instead of stopping to ask.
- Web page: "Open in Claude" now fills in the prompt too (`claude.ai/new?q=`).

## 2.1.0 (2026-12-15)

- **One look instead of ten.** `go.py --plan` searches all answers, drops posters, scans, artworks, statues, satellite images and borrowed names (a helicopter called Wolf) by title and Commons categories before anyone looks, ranks the rest and draws one board: 1,320 image tokens for ten answers instead of ten 24-photo sheets (about 21,000). `picks.json` holds the default pick per row; the agent changes only wrong rows.
- **Depicts search.** Answers with a Wikidata item (from the bundled catalogue, else a Wikidata search checked against the category) also search Commons by the *depicts* statement. The agent's own words go first: measured, they beat depicts when they are good.
- **Review sheet.** `posters/review.jpg` shows every post and story small (about 1,100 image tokens) instead of two full-size sheets (6,499).
- **Do the whole job without asking** (from 1.2): `go.py` searches, picks, downloads and renders; held-back quotes are listed at hand-over instead of blocking.
- SKILL.md: `compatibility` field, search guidance for colours and drinks, eval cases in `evals/` (`claude plugin eval` layout), measurement in `docs/messung-2026-12-15/`, `tools/fotos_messen.py`.

## 2.0.0 (2026-12-14)

**More text**
- Each answer can carry an `explanation` (2-3 sentences) and a `moment` (a quote or paraphrase from earlier chats, at most 20 words). Old answer files render pixel-identical to 1.1.
- Stories set the explanation and the quote typographically. When the text would cover too much of the photo, the story keeps answer and reason and the rest moves to a "why" frame (`NN-cat-why.jpg`, web style "Warum").
- Feed posters stay calm: reason plus an optional short quote. The carousel ends with "How <AI> got there" (`11-summary.jpg`, web style "Woran die KI das festmacht").
- Example data is marked fictional in the file and on the poster ("FICTIONAL EXAMPLE").

**Privacy**
- The prompts forbid quotes about health, money, relationships, other people, work, addresses, religion, politics and sexuality, cap quotes at 20 words and ask for paraphrase when in doubt.
- Every quote is shown before rendering: web tool list with a checkbox each, `series.py --check-quotes`, `quotes.txt`. A warning list holds back quotes that hit such words until the user approves them (`quotes_ok`).
- "Zitate weglassen" / `--no-quotes` removes every quote from posters, caption, report and `quotes.txt`.

**All AIs**
- The poster names the AI that answered ("MY ANIMAL ACCORDING TO CLAUDE"); default stays ChatGPT. The year defaults to the current year.
- Tolerant parser in Python (`answers.py`) and JavaScript (`src/daten.js`), tested on the same fixtures: code fences, text around the JSON, trailing commas, smart quotes, German or English keys, flat, nested, per-item and list forms. Fixes the web tool reading English JSON as "?" and the skill not reading the flat PROMPT.md format.
- `PROMPT.md` (German) and `PROMPT.en.md`: one universal prompt, memory settings for ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI and Le Chat (with sources and dates), and a fallback without memory. `references/prompt.md` is generated from both.
- Copy texts for a ChatGPT Project, a Gemini Gem and a Claude Project (`assistants/README.md`). Custom GPTs were retired on 11 Dec 2026; the old guide is marked as such.
- `npx skills add` checked from a local path for Claude Code, Codex, Cursor and Gemini CLI (install location only).

**Stable mode**
- Prompt A asks for ten trait scores (1-5, with one evidence sentence each); `stable.py` and the web tool take the median of up to three runs and pick each answer from a fixed, versioned catalogue: nearest archetype, then nearest item, integer maths only, fixed hysteresis, ties go to the better-known item and then the alphabet. Python and JavaScript give identical results (tested over 1,000 profiles).
- The profile is frozen in `profil.json` / localStorage. A second run says "same profile, same result" or lists what changed and which answers that changes. Prompt B writes reasons, explanations and quotes for the fixed answers.
- Catalogues built from Wikidata (CC0) with `tools/katalog_bauen.py`, gzip with sha256 in the manifest, embedded in `poster.html` and decompressed only when stable mode is used. Numbers in the README and `assets/katalog/stabilitaet-v1.json`.

**One prompt, one link (`web/`)**
- A static, mobile-first page (German/English by browser language): copy one prompt, the AI replies with one link back to the page, the page renders the posters from the part after `#`. No server storage, no tracking, no third-party scripts, strict CSP, user values only via `textContent` and canvas.
- Truncated links (no closing `ende=1`) and damaged page-built links (FNV-1a `c=` checksum) get a clear message and a paste field. Stable mode sends only `p=` (ten digits); Prompt B adds reasons without changing answers.
- One hand-picked Commons photo per stable-mode type and category (`web/fotos.json`, `tools/fotos_bauen.py` with contact sheets); free mode uses a mood photo per category or an opt-in Commons search for the answer word.
- Share sheet with files (Web Share API), ZIP fallback, caption with photo credits, page address in the footer (`web/config.js`), comparison of two links with deterministic "in common".
- `tools/test_web.py` (Chromium + WebKit, phone viewport). `SECURITY-NOTIZEN.md` lists the attack-surface assumptions.

**Other**
- Review of 1.1 in `REVIEW-2026-12-14.md`. `TECHSTACK.md` describes how the project is built.
- CI checks that `references/prompt.md` is in sync and runs the stable-mode browser test.

## 1.1.0 (2026-12-14)

- `series.py`: one command turns `series.json` into a carousel with a cover, ten stories, contact sheets, `caption.txt` with all photo credits, and `report.json`.
- Instagram-ready output: 1080 px sRGB JPEGs (quality 95, no chroma subsampling), new 3:4 format for the profile grid, ICC photos converted to sRGB.
- Readable on any photo: the renderer measures the photo behind the text and darkens that band to a contrast floor (skill and web tool).
- Design review fixes (two independent critics, judged at phone size):
  - The credits block is now the cast, all ten answers in a fixed order with the current one highlighted, readable on a phone.
  - Footer set in the poster's condensed face.
  - Photo credit moved inside the 3:4 profile-grid crop, over the dark area.
  - Story text clear of Instagram's header and reply bar.
  - Lighter overlay; the readability floor handles bright photos.
- Carousel cover is a poster like the others: one photo, "WHO AM I?", all ten answers.
- Auto-crop based on saliency, and `--preview-crops` to choose a crop by eye.
- `find_photo.py` builds the contact sheet three times faster, downloads up to 3840 px, lists portrait photos first, takes a Commons link directly (`get <link> --name city`) and names files by category.
- Fixes from a fresh-agent run of the skill: titles with descenders no longer touch the text below, the photo credit word follows the poster language (Foto/Photo), photos up to 3840 px wide download in full, clear message when Commons rate-limits, SKILL.md uses `python3`.
- Same input, same bytes: seeded film grain. Tests for determinism, a white photo and small photos.
- One-line install: `npx skills add` and a Claude Code plugin marketplace (`.claude-plugin/`). The skill moved to `skills/who-am-i-poster/`.
- New README with a before/after hero and a carousel preview, and a reproducible example series (`examples/make-demo.sh`).

## 1.0.0 (2026-12-14)

- New default style **Foto**: one openly licensed photo full-bleed with a text overlay, in feed and story sizes.
- Agent Skill `who-am-i-poster` for Claude, ChatGPT (Business, Enterprise, Edu) and Codex. It ships a Pillow renderer (`poster.py`) and a Wikimedia Commons photo finder with a contact sheet (`find_photo.py`).
- Custom GPT guide for ChatGPT Free and Plus.
- English README, example posters with credits, CI and a release workflow that attaches the skill zip.
- Web tool `poster.html` with the styles Karte, Beleg, Kino, Stapel and Raster (TMDB, Openverse, Pexels, Unsplash).
