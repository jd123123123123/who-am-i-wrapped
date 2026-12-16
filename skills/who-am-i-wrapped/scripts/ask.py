#!/usr/bin/env python3
"""Bring the prompt to the user's AI and fetch the reply, so nobody has to open PROMPT.md.

  python3 ask.py open --ai chatgpt --lang de   # copies the prompt and opens the chat with it filled in
  python3 ask.py read                          # saves the AI's reply from the clipboard as answers.json

The user's part is two clicks: send the prompt, then press the copy button under the reply.
The reply is read as it is (code fence, text around it, trailing commas, German or English keys) and saved
as the JSON the AI wrote, word for word; the agent then only adds search words.

ChatGPT, Claude and Perplexity take the prompt in the link (?q=, the same links docs sites use for
"Open in ChatGPT/Claude"). The others open with the prompt in the clipboard: paste with Cmd+V / Ctrl+V.
"""
import argparse, json, pathlib, platform, re, shutil, subprocess, sys, urllib.parse, webbrowser

HERE = pathlib.Path(__file__).resolve().parent
REFS = HERE.parent / 'references'  # prompt.en.md, prompt.de.md (built from PROMPT*.md)
sys.path.insert(0, str(HERE))
import answers as A  # noqa: E402

# Chat apps and how to hand them a prompt. "{q}" = URL-encoded prompt; None = open the page, prompt in clipboard.
CHATS = {
    'chatgpt': ('ChatGPT', 'https://chatgpt.com/?q={q}'),
    'claude': ('Claude', 'https://claude.ai/new?q={q}'),
    'perplexity': ('Perplexity', 'https://www.perplexity.ai/search?q={q}'),
    'copilot': ('Copilot', 'https://copilot.microsoft.com/'),
    'grok': ('Grok', 'https://grok.com/'),
    'lechat': ('Le Chat', 'https://chat.mistral.ai/chat'),
    'gemini': ('Gemini', 'https://gemini.google.com/app'),
    'meta': ('Meta AI', 'https://www.meta.ai/'),
}
ALIAS = {'gpt': 'chatgpt', 'openai': 'chatgpt', 'mistral': 'lechat', 'le chat': 'lechat', 'bard': 'gemini',
         'meta ai': 'meta', 'microsoft copilot': 'copilot'}
URL_MAX = 7000  # longer links get cut by some apps; then the clipboard carries the prompt


def prompt(lang='de', mode='free'):
    """The prompt text from references/prompt.<lang>.md: free mode (one prompt) or stable mode prompt A."""
    ref = REFS / f'prompt.{lang}.md'
    text = ref.read_text(encoding='utf-8')
    head = {('de', 'free'): '## Modus Frei', ('en', 'free'): '## Free mode',
            ('de', 'stable'): '### Prompt A', ('en', 'stable'): '### Prompt A'}[(lang, mode)]
    m = re.search(re.escape(head) + r'.*?```text\n(.*?)\n```', text, re.S)
    if not m: sys.exit(f'Prompt not found in {ref} ({lang}, {mode})')
    return m.group(1).strip()


def link(ai, text):
    name, url = CHATS[ai]
    if '{q}' not in url: return name, url, False
    full = url.format(q=urllib.parse.quote(text, safe=''))
    return (name, full, True) if len(full) <= URL_MAX else (name, url.split('?')[0], False)


def copy(text):
    for cmd in (['pbcopy'], ['wl-copy'], ['xclip', '-selection', 'clipboard'], ['xsel', '-ib'], ['clip']):
        if shutil.which(cmd[0]):
            try: subprocess.run(cmd, input=text.encode('utf-16le' if cmd[0] == 'clip' else 'utf-8'), check=True); return True
            except Exception: pass
    return False


def paste():
    for cmd in (['pbpaste'], ['wl-paste', '-n'], ['xclip', '-selection', 'clipboard', '-o'], ['xsel', '-ob'],
                ['powershell', '-NoProfile', '-Command', 'Get-Clipboard -Raw']):
        if shutil.which(cmd[0]):
            try: return subprocess.run(cmd, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
            except Exception: pass
    return None


def cmd_open(a):
    ai = ALIAS.get(a.ai.lower(), a.ai.lower().replace(' ', ''))
    if ai not in CHATS: sys.exit(f'Unknown AI "{a.ai}". Known: {", ".join(CHATS)}')
    text = prompt(a.lang, a.mode)
    copied = copy(text)
    name, url, filled = link(ai, text)
    opened = False if a.no_browser else webbrowser.open(url)
    de = a.lang == 'de'
    if filled:
        step = (f'{name} ist offen, der Prompt steht schon drin: abschicken.' if de else
                f'{name} is open with the prompt filled in: send it.')
    else:
        step = (f'{name} ist offen: Prompt mit Cmd+V (Windows: Strg+V) einfügen und abschicken.' if de else
                f'{name} is open: paste the prompt with Cmd+V (Windows: Ctrl+V) and send it.')
    tail = ('Dann unter der Antwort auf „Kopieren“ klicken und hier „fertig“ schreiben.' if de else
            'Then click "Copy" under the reply and say "done" here.')
    if not opened:
        step = (f'Öffne {url}\n' + ('Der Prompt steht dann schon drin: abschicken.' if filled else 'Prompt mit Cmd+V (Windows: Strg+V) einfügen und abschicken.')
                if de else f'Open {url}\n' + ('The prompt is filled in: send it.' if filled else 'Paste the prompt with Cmd+V (Windows: Ctrl+V) and send it.'))
    print(step)
    print(tail)
    if not copied: print('(No clipboard tool found; the prompt follows.)\n\n' + text)
    print(f'\nlink={url[:80]}{"…" if len(url) > 80 else ""} filled={filled} copied={copied} opened={opened}', file=sys.stderr)


def cmd_read(a):
    text = paste()
    if text is None: sys.exit('No clipboard tool found. Ask the user to paste the reply into the chat instead.')
    data = A.extract_json(text)
    parsed = A.parse(data) if data else None
    n = len([v for v in (parsed or {}).get('answers', {}).values() if v])
    if n < 3:
        sys.exit('The clipboard does not hold the AI reply yet (found %d answers). Ask the user to press "Copy" '
                 'under the reply, or to paste it into the chat.' % n)
    out = pathlib.Path(a.out); out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{out}: {n} answers from {A.ki_name(parsed) or "the AI"}. Next: python3 "{HERE / "go.py"}" {out} --plan')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    o = sub.add_parser('open', help='copy the prompt and open the chat with it')
    o.add_argument('--ai', default='chatgpt', help=', '.join(CHATS))
    o.add_argument('--lang', choices=['de', 'en'], default='de')
    o.add_argument('--mode', choices=['free', 'stable'], default='free')
    o.add_argument('--no-browser', action='store_true', help='print the link instead of opening it')
    o.add_argument('--print', action='store_true', help='only print the prompt')
    r = sub.add_parser('read', help='save the AI reply from the clipboard')
    r.add_argument('--out', default='answers.json')
    a = p.parse_args()
    if a.cmd == 'open' and a.print: print(prompt(a.lang, a.mode)); return
    {'open': cmd_open, 'read': cmd_read}[a.cmd](a)


if __name__ == '__main__':
    main()
