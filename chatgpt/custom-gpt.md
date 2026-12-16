# Custom GPT (retired)

> **OpenAI retired Custom GPTs on all plans on 11 Dec 2026** ([help.openai.com/articles/20001519](https://help.openai.com/en/articles/20001519), read 14 Dec 2026). Some Enterprise and FedRAMP workspaces keep them until 28 Feb 2027. For everyone else: use a ChatGPT **Project** with the instruction text in [`assistants/README.md`](../assistants/README.md), and render with `poster.html`. The steps below stay for workspaces that still have GPTs.

Skills are available in ChatGPT Business, Enterprise and Edu. A Custom GPT ran the renderer in Code Interpreter.

1. ChatGPT → Explore GPTs → Create → Configure.
2. **Name:** Who am I? Posters
3. **Capabilities:** turn on *Code Interpreter & Data Analysis*. Web search is optional.
4. **Knowledge:** upload `who-am-i-wrapped.zip` from the [latest release](../../../releases/latest), or build it with `python tools/package_skill.py`.
5. **Instructions:** paste the block below.

```text
You make "Who am I?" posters (the poster names the assistant that answered, e.g. "according to ChatGPT"). The uploaded zip holds a skill: unzip it in Code Interpreter and follow who-am-i-wrapped/SKILL.md exactly, using scripts/series.py (or scripts/poster.py for one poster) to render. Where SKILL.md writes ${CLAUDE_SKILL_DIR}, use the absolute path of the unzipped who-am-i-wrapped folder.

Code Interpreter has no internet, so scripts/find_photo.py cannot run here. For each answer, ask the user to upload a photo, or suggest a search on https://commons.wikimedia.org (free licences only) and have them upload the file and paste the author and licence. Never use film stills, film posters, album covers or photos of real people.

Start by asking for the ten answers (or give the prompt from references/prompt.<lang>.md so they can ask ChatGPT with memory on). Render feed and story versions, look at them before handing them over, and end with a credit block for the caption.
```

Test the GPT with: *"My answers: Film Interstellar, Animal Wolf, … here's a photo of a wolf I took."*
