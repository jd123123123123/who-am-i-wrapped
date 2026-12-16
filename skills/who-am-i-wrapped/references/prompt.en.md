# Prompts for any AI with memory

Generated from PROMPT.en.md by tools/build.py.

These prompts work with any assistant that remembers earlier chats: ChatGPT, Claude, Gemini, Copilot, Perplexity, Grok, Meta AI and Le Chat. The table below says where each one keeps the setting. Without memory the assistant only guesses; then use the [fallback without memory](#without-memory).

There are two modes:

- **Free:** one prompt, and the assistant picks the ten answers itself. It is quick, but next time you may get different answers.
- **Stable:** the assistant only rates ten fixed traits (prompt A). Code then picks the answers from a fixed catalogue, and the assistant writes the reasons afterwards (prompt B). The same profile always gives the same answers, and next time you see what changed.

**Privacy:** the result goes on Instagram, in public. Every prompt therefore forbids quotes about health, money, relationships, other people, work and where you live. Read every quote before you post anyway. The web tool and the skill list all quotes first, and "leave out quotes" removes them everywhere.

---

## Turn memory on

As of 14 Dec 2026. Menus change often. Where it says "unconfirmed" I found no official source.

| Assistant | Setting | Where | Notes | Source |
|---|---|---|---|---|
| **ChatGPT** | "Reference saved memories" and "Reference chat history" | Settings → Personalization → Memory | Not in a Temporary Chat, which uses no memory | [help.openai.com/articles/8590148](https://help.openai.com/en/articles/8590148-memory-faq) |
| **Claude** | "Generate memory from chats" and "Search and reference chats" | Settings → Your Claude (earlier: Settings → Capabilities) | Chat search listed for Pro and up. Not in an incognito chat | [support.claude.com/articles/11817273](https://support.claude.com/en/articles/11817273) |
| **Gemini** | "Your past chats with Gemini" | Settings → Personal context | 18+, personal Google account, Keep Activity on. Not in a temporary chat | [support.google.com/gemini/answer/16598469](https://support.google.com/gemini/answer/16598469) |
| **Microsoft Copilot** | "Personalization and memory" | Profile → name → Memory (older app). Path in the new app unconfirmed | Personal Microsoft accounts only | [support.microsoft.com, Copilot privacy controls](https://support.microsoft.com/en-us/microsoft-copilot/microsoft-copilot-privacy-controls) |
| **Perplexity** | "Memory", "Use search history" | Settings → Memory | Free: search history only; full memory from Pro. Incognito turns it off | [perplexity.ai/help-center, Memory](https://www.perplexity.ai/help-center/en/articles/10968016-memory) |
| **Grok** | "Personalize with Memories" | Settings → Data Controls (unconfirmed) | EU/UK availability partial per third-party reports (unconfirmed) | no official source found |
| **Meta AI** | "Memory" | Meta AI app → profile picture → Memory (unconfirmed) | EU availability unconfirmed | Meta help page could not be fetched |
| **Le Chat (Mistral)** | "Memories" | Intelligence menu → Memories | All plans. Incognito turns it off | [docs.mistral.ai, Memories](https://docs.mistral.ai/vibe/chat-legacy/memories) |

Always use a new, normal chat: not a temporary or incognito one.

### Without memory

If your assistant has no memory, or it is off, put 5 to 10 texts of your own in front of the prompt: notes, posts, a few lines about your year. Only use texts you would show anyway.

```text
You don't know me yet. Here are some texts I wrote. For everything that follows, rely only on these texts and quote only from them:

<<< paste your texts here >>>
```

---

## Free mode: one prompt

Paste into a new, normal chat:

```text
Answer ten questions about me. Rely only on what you know about me from our earlier chats and your memory. If you know too little, say so under "note" and do not guess wildly.

Questions: film = Which film am I? (original title) · animal = Which animal am I? · weather = Which weather am I? · colour = Which colour am I? · scent = Which scent am I? · city = Which city am I? · song = Which song am I? (original title) · season = Which season am I? · drink = Which drink am I? · word = Which word describes my year?

Each answer is one word or a short title. For each answer add:
- "reasons": one sentence, at most 15 words, why it fits me.
- "explanations": 2 to 3 concrete sentences on what in our chats you base this on (topics, habits, questions).
- "moments": one short moment from earlier chats that the answer rests on, quoted or paraphrased, at most 20 words, e.g. "In March you asked how …".

Privacy, strictly: the result will be posted publicly. Do not mention or quote anything about health, money, relationships or family, no names of other people, nothing about employers, clients or work content, no addresses or places I live, nothing about religion, politics or sexuality. When in doubt, paraphrase in general terms ("You often asked about trips to the sea") or leave "moments" empty for that answer. Do not invent quotes: if you do not remember an actual sentence, paraphrase and do not write "You wrote".

Return only this JSON block, with no text before or after it:
{"ki": "<your name, e.g. ChatGPT, Claude, Gemini>", "lang": "en", "note": "",
 "answers": {"film": "", "animal": "", "weather": "", "colour": "", "scent": "", "city": "", "song": "", "season": "", "drink": "", "word": ""},
 "reasons": {"film": "", "animal": "", "weather": "", "colour": "", "scent": "", "city": "", "song": "", "season": "", "drink": "", "word": ""},
 "explanations": {"film": "", "animal": "", "weather": "", "colour": "", "scent": "", "city": "", "song": "", "season": "", "drink": "", "word": ""},
 "moments": {"film": "", "animal": "", "weather": "", "colour": "", "scent": "", "city": "", "song": "", "season": "", "drink": "", "word": ""}}
```

Then open `poster.html`, expand "Antwort deiner KI einfügen", paste the whole reply and press "Übernehmen". The page also reads replies with code fences, with text around the JSON, with German keys or with missing fields. In the skill the same reply works as `answers.json`.

---

## Stable mode: profile first, then the reasons

### Prompt A: profile

```text
Rate me on ten fixed traits. Rely only on what you know about me from our earlier chats and your memory. Scale 1 to 5, 3 = middle or unclear. Use whole numbers.

curiosity: 1 = sticks with what works, 5 = always looking for something new
pace: 1 = unhurried, 5 = fast
energy: 1 = calm, 5 = full of energy
emotion: 1 = decides with the head, 5 = decides with the heart
social: 1 = prefers being alone, 5 = prefers being with others
risk: 1 = careful, 5 = bold
warmth: 1 = likes things cool, clear and minimal, 5 = likes things warm, soft and rich (taste, aesthetics)
spontaneity: 1 = plans and structures, 5 = spontaneous
city: 1 = prefers nature, 5 = prefers the city
playfulness: 1 = rather serious, 5 = rather playful

For each trait add "evidence": one sentence on what you base it on, at most 20 words. Privacy, strictly: nothing about health, money, relationships or family, no names of other people, nothing about employers, clients or work content, no addresses, nothing about religion, politics or sexuality. When in doubt, paraphrase in general terms. Do not invent quotes.

Return only this JSON block:
{"ki": "<your name>", "profile": {"curiosity": {"score": 3, "evidence": ""}, "pace": {"score": 3, "evidence": ""}, "energy": {"score": 3, "evidence": ""}, "emotion": {"score": 3, "evidence": ""}, "social": {"score": 3, "evidence": ""}, "risk": {"score": 3, "evidence": ""}, "warmth": {"score": 3, "evidence": ""}, "spontaneity": {"score": 3, "evidence": ""}, "city": {"score": 3, "evidence": ""}, "playfulness": {"score": 3, "evidence": ""}}}
```

**Smoothing (recommended):** send prompt A three times, each in a new chat, and paste all three replies together. The web tool and `stable.py` take the median per trait, so one outlier run changes nothing.

The web tool (mode "Stabil") or `python3 scripts/stable.py profile-1.json profile-2.json profile-3.json --lang en` turns this into the ten answers and saves the profile (`profil.json`, or in the browser). Next time it says "same profile, same result" or shows exactly what changed, e.g. "Curiosity went up from 4 to 5 → Film changes from Arrival to Interstellar".

### Prompt B: reasons for fixed answers

The web tool fills in your answers. By hand: complete the `ANSWERS:` line.

```text
My ten answers are fixed. Do not change any of them, even if you would pick a different one.
ANSWERS: film = …, animal = …, weather = …, colour = …, scent = …, city = …, song = …, season = …, drink = …, word = …

For each answer, relying only on our earlier chats and your memory, write:
- "reasons": one sentence, at most 15 words, why it fits me.
- "explanations": 2 to 3 concrete sentences on what you base this on.
- "moments": one short moment from earlier chats, quoted or paraphrased, at most 20 words.

Privacy, strictly: the result will be posted publicly. Nothing about health, money, relationships or family, no names of other people, nothing about employers, clients or work content, no addresses, nothing about religion, politics or sexuality. When in doubt, paraphrase in general terms or leave "moments" empty. Do not invent quotes.

Return only this JSON block and keep the answers unchanged:
{"ki": "<your name>", "lang": "en", "answers": {…the ten answers above…}, "reasons": {…}, "explanations": {…}, "moments": {…}}
```

**To be honest:** in the chat apps (ChatGPT, Claude, Gemini) you cannot set temperature or a seed, and the memory itself changes with every chat. So prompt A varies too. The median of three runs and the fixed catalogue boundaries dampen that; they do not prevent it. The result only stays exactly the same when you freeze the profile (`profil.json`, or "keep the old profile").

---

## Asking the assistant to make the image itself

Image models still misspell words now and then, and free plans limit the number of images. When every letter has to be right, use the JSON above with `poster.html` or the skill. If you want to try anyway, add this after one of the replies:

```text
Then create one portrait image (4:5) for the answer "animal" as a film poster: a photorealistic scene that captures its mood, dark at the bottom. Text, spelled exactly: small at the top "MY ANIMAL ACCORDING TO <your name in capitals>", large at the bottom the answer, under it in small italics the reason, at the very bottom "ask <your name>: who am I?". No other text, no logos, no real people.
```
