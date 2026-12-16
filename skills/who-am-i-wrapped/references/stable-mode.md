# Stable mode and background

Read this only when the user asks for stable mode, or asks why the skill works the way it does.

## Stable mode (same profile, same answers)

If the user wants answers that do not change from run to run, use the stable mode instead of free answers:
1. The user pastes prompt A (`python3 "${CLAUDE_SKILL_DIR}/scripts/ask.py" open --mode stable --lang en`, or `references/prompt.<lang>.md`) into their AI (ideally three times, in new chats). It returns ten trait scores from 1 to 5.
2. `python3 "${CLAUDE_SKILL_DIR}/scripts/stable.py" profile-1.json profile-2.json profile-3.json --lang en --out answers.json --profile-out profil.json` takes the median per trait and picks each answer from the fixed catalogue in `assets/katalog/v1/` (nearest archetype, then nearest item; no LLM, no randomness). It prints the catalogue id. Keep `profil.json`.
3. Next time pass `--frozen profil.json`: it prints "Gleiches Profil = gleiches Ergebnis." or which traits changed and what that changes; the frozen answers stay unless `--update` is given.
4. The user pastes prompt B (with the answers filled in) into their AI for reasons, explanations and moments. Merge them into `answers.json` and continue with step 2 of SKILL.md. Stable-mode answers come from the catalogue, so `go.py` already knows their Wikidata items.

Be honest with the user: chat apps do not let anyone set temperature or a seed, and memory itself changes, so the scores vary between runs. The median and the catalogue boundaries dampen that; only the frozen profile is fully repeatable.

## Why it is built this way

Picking by eye is what makes the series good, and it is the only step that costs image tokens (one per 28 × 28 pixel patch), which stay in the conversation and are re-read on every later turn. Version 1 showed one 24-photo sheet per answer plus two full-size series sheets: about 28,000 image tokens per series. Filtering by metadata first and showing the survivors small and together brings that to about 2,500 (board 1,320 plus review 1,139), and still about 4,900 with one correction round. Measured on real answers in `docs/messung-2026-12-15/` of the repository: without search words the first photo was right in 8 of 10 rows instead of 6; with good search words both ways got 6 of 10, which is why you still look at the board.
