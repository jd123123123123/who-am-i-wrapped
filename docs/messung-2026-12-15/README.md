# Photo choice, measured (15.12.2026)

Same ten answers (film Interstellar, animal Wolf, weather Sommergewitter, colour Electric Blue, scent Zedernholz, city Kopenhagen, song Midnight City, season Frühling, drink Espresso, word Aufbruch), both ways, live Wikimedia Commons, one request at a time (`tools/fotos_messen.py`).

## Image tokens (one token per 28 × 28 pixel patch)

| | 1.x | 2.1 |
|---|---|---|
| Choosing photos | 10 contact sheets of 24 photos, 21,280–21,840 tokens | 1 board, 10 rows × 4 photos, 1,320 tokens |
| Last check | `sheet-feed.jpg` + `sheet-story.jpg`, 6,499 tokens | `review.jpg`, 1,139 tokens |
| One pass | about 27,800 | 2,459 (about 11× less) |
| With one correction round (second board + second review) | – | 4,918 |

Images stay in the conversation, so every later turn re-reads them; the saving repeats on every turn after the look.

## Is the first photo already right? (blind judge, Sonnet, boards shown as X/Y in random order)

| Input | 1.x first photo usable | 2.1 first photo usable | usable photos on the board, 1.x → 2.1 |
|---|---|---|---|
| Answers as they are (no search words) | 6 / 10 | 8 / 10 | 25 → 32 |
| With search words written by the agent | 6 / 10 | 6 / 10 | 26 → 28 |

- Files dropped by the metadata filter before anyone looked: 30 (raw) and 22 (with words) across ten answers: artworks, scans, pages, a sculpture, signs, a MODIS satellite image.
- The depicts search (Wikidata item on the Commons file) helps when the answer is searched as it is (Kopenhagen: city views instead of a weather vane). With good search words it made rows worse (Copenhagen: weather vane instead of Nyhavn), so 2.1 uses the agent's words first and depicts as the safety net.
- Still weak on Commons whatever the code does: colours (Electric Blue) and drinks (product shots on white). SKILL.md now tells the agent to search for a scene the colour fills and a drink in a place with light.

## End to end (`go.py`, MacBook M3 Pro)

- `--plan` (10 answers, search + filter + board): 38 s
- render (download 10 photos, 21 images, review): 111 s
- correction round for 5 rows: about 60 s
- Boards and review of this run: `board-runde2.jpg`, `review.jpg`; first-round boards: `roh-alt.jpg`, `roh-neu.jpg`.

Judged by one model on one set of answers: a direction, not a benchmark.

## End-to-end: the whole job, old skill against new

Same request for both ("make Instagram posters from these ten answers", the list from above, handle given), each run by a fresh Claude Sonnet agent that only had the skill and was told no one would answer questions. One run each, so this shows a direction, not a statistic. The 2.0 time includes the agent working around the crop crash below, and the 2.0 agent was told to decide itself where the skill would have asked.

| | 2.0 (d4de640) | 2.1 |
|---|---|---|
| Images opened (reported by the agents) | 11 | 2 |
| Wall time | 883 s | 289 s |
| Tokens (whole agent run) | 123,328 | 85,390 |
| Posters | 11 feed + 10 story | 12 feed + 10 story |
| Graders passed (evals/full-series-from-pasted-list) | 5 of 6 | 6 of 6 |

The 2.0 run also hit a renderer crash: float rounding put the crop box 0.00000000000006 px outside a 1600 × 924 photo. The same bug was in 2.1; it is fixed with a regression test (`test_crop_box_never_negative`). Both agents named Electric Blue and cedar as their weakest rows, the same rows the blind judge marked.
