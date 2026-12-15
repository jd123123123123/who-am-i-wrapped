# Related skills, searched 15.12.2026

A web search of the skill registries (skills.sh, skillsdirectory, tessl, claudskills, skillsmp) for skills that do what this one does: answers from your own AI → free photos → Instagram posters. Based on the listings only; none of these was installed or run.

| Skill | What it does | Difference to who-am-i-poster |
|---|---|---|
| tipsai/claude-wrapped-2026 | Year-in-review of your Claude usage (Claude Code history, account data, git) as a local web app | Usage statistics, not an AI's picture of you; no photos, no Instagram formats |
| github-wrapped (several) | Year-in-review of GitHub activity | Same: statistics, needs `gh` |
| marcolang/marketing-skills instagram-carousel | HTML carousels exported as 1080 × 1350 PNG | Text/design slides; no photo search, no licence credits |
| claudskills instagram-photo-text-overlay | Text on a photo you supply | No photo search, no readability measurement |
| fuzheado/Wikipedia-AI-Skills wikimedia-commons | Commons search, upload and licensing | Search only; no ranking, no contact sheet, no rendering |
| tdimino/claude-code-minoan image-well / image-forge | Search 12 image APIs incl. Commons / contact sheets from local files | Not combined; no metadata filter, nothing on vision-token cost |

None of the listings combines Commons search, a metadata filter, one contact sheet for all answers, and rendering with licence credits, and none mentions the cost of vision tokens. That is a statement about this search, not proof that no such skill exists.

## Measured against claude-wrapped (nateherkai), 15.12.2026

Files read from GitHub, nothing of it installed or run. The two skills read different sources (claude-wrapped: the local Claude Code history; this skill: what a chat AI remembers, plus free photos), so this compares how they are built, not which result is nicer.

| | claude-wrapped | who-am-i-wrapped 3.1.1 |
|---|---|---|
| SKILL.md, read on every call | 7.0 KB | 14.3 KB (16.2 KB before moving stable mode to `references/`) |
| Output | one HTML story page + 1080 × 1920 card | one HTML story page + 11 feed posters + 10 stories + caption |
| Requests from the page to other servers | 3 (Google Fonts CSS and font files) | 0 (fonts embedded, Content Security Policy `default-src 'none'`) |
| Works offline, inside a chat sandbox | fonts fall back without network | yes |
| Photos | none | Wikimedia Commons, free licences, credit on every image |
| Image tokens to choose photos | none needed | 1,320 for all ten answers (board 656 × 1540 px) |
| Tests in CI | none in the repository | 76 pytest + browser tests in Chromium and WebKit |

Where claude-wrapped is ahead: its instructions are half the size, and it needs no answers from another AI. Where this skill is ahead: no outside requests, real photos with licence credits, ready Instagram formats, and tests.
