# What one run costs, 3.1.2 against 3.2.0 (16.12.2026)

Same answers for both (`answers.json` here: the ten answers of the 15.12. measurement with search words, a reason, an explanation and a moment each), same machine, live Wikimedia Commons. 3.1.2 ran from a worktree of tag `v3.1.2`. 3.2.0 reused the candidates and photos of that run (`--keep`), so both rendered the same ten photos and only the instructions and the script output differ. `messen.py` counts what the model reads; the raw numbers are in `alt-3.1.2.json` and `neu-3.2.0.json`, the script output in `*-plan.out.txt` and `*-render.out.txt` (local paths replaced by `<skill-dir>`).

**Method.** Text tokens = bytes / 4, the same rough rule as `docs/vergleich-2026-12-16.md` (an estimate; German output counts the same). Image tokens = one per 28 × 28 pixel patch of the two images the skill tells the model to open. Tool calls = the calls the SKILL.md of that version prescribes for a normal run in Claude Code with a pasted list of answers, counting the `Write` of `answers.json` and every `Read`, not counting edits of `picks.json` (only when a photo is wrong).

## Text the model reads in a normal run

| | 3.1.2 | 3.2.0 |
|---|---|---|
| SKILL.md (read on every call) | 14,267 B | 8,017 B |
| `series.py --check-quotes` output | 763 B | – (go.py prints the quotes) |
| `go.py --plan` output | 1,031 B | 1,301 B (quotes + NEXT block) |
| `go.py` render output | 2,306 B | 858 B (check list + NEXT block) |
| `Read posters/report.json` | 9,621 B | – (go.py prints what it flags) |
| **Sum** | **27,988 B ≈ 7.0k tokens** | **10,176 B ≈ 2.5k tokens (−64 %)** |
| Memory path, extra (the assistant answers from its own memory) | `references/prompt.md` 22,071 B ≈ 5.5k | `ask.py open --print --lang de` 2,369 B ≈ 0.6k (−89 %) |

The prompt file is now split per language (`references/prompt.en.md` 10.6 KB, `prompt.de.md` 11.4 KB) and the memory path does not read it at all: `ask.py` prints only the free-mode prompt. The file is read only when settings for turning memory on are needed.

## Tool calls and round trips

| Flow | 3.1.2 | 3.2.0 |
|---|---|---|
| Pasted list (Claude Code) | 7: Write answers, check quotes, plan, Read board, render, Read review, Read report.json | 5: Write answers, plan, Read board, render, Read review |
| Memory path (claude.ai / ChatGPT app with scripts) | 8: Read prompt.md + the 7 above | 6: `ask.py --print` + the 5 above |
| Coding agent asks the user's chat app | 9 + one user turn | 7 + one user turn |

Every script step now ends with a `NEXT:` block that names the image to read and the exact command (with the absolute script path) to run next, so the agent does not need the prose for step 3 and 4 or the report file.

## Image tokens (measured on this run)

| | 3.1.2 | 3.2.0 |
|---|---|---|
| `work/board.jpg` (10 rows × 4) | 1,320 | 1,320 |
| `posters/review.jpg` (12 feed + 10 story, `-why` frames left out) | 1,139 | 1,139 |
| One pass | 2,459 | 2,459 |

Unchanged on purpose: picking photos by eye is the step that makes the series good, and the board already costs about 11× less than 1.x (see `docs/messung-2026-12-15/`).

## Time (MacBook, this run)

- 3.1.2 `--plan`: 374 s (Commons was slow today; 38 s on 15.12.), render with download: 126 s.
- 3.2.0 render with the same photos (`--keep`, no download): 41 s.

One run on one set of answers: a direction, not a benchmark. Absolute paths in the script output make the byte counts vary by a few dozen bytes between machines.
