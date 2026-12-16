#!/usr/bin/env python3
"""Zip the skill for upload to Claude (claude.ai → Settings → Capabilities → Skills) or ChatGPT (Skills → Upload).
Run: python tools/package_skill.py  ->  dist/who-am-i-wrapped.zip

claude.ai and the Skills API reject frontmatter keys they do not know ("Unexpected key(s) in SKILL.md
frontmatter: argument-hint"), so Claude-Code-only keys are left out of the zipped SKILL.md. The plugin
(installed from the marketplace) keeps them."""
import pathlib, re, zipfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'who-am-i-wrapped'
# Keys claude.ai skill uploads accept (code.claude.com/docs/en/skills, frontmatter reference).
UPLOAD_KEYS = ('name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools')


def upload_skill_md(text):
    """SKILL.md with only the frontmatter keys claude.ai accepts (indented lines belong to the key above)."""
    m = re.match(r'---\n(.*?\n)---\n', text, re.S)
    keep, lines = True, []
    for line in m.group(1).splitlines(keepends=True):
        if not line[:1].isspace():
            keep = line.split(':', 1)[0].strip() in UPLOAD_KEYS
        if keep: lines.append(line)
    return '---\n' + ''.join(lines) + '---\n' + text[m.end():]


def main():
    out = ROOT / 'dist' / 'who-am-i-wrapped.zip'; out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SKILL.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts and f.name != '.DS_Store':
                arc = pathlib.Path('who-am-i-wrapped') / f.relative_to(SKILL)
                if f == SKILL / 'SKILL.md': z.writestr(str(arc), upload_skill_md(f.read_text(encoding='utf-8')))
                else: z.write(f, arc)
    print(out, round(out.stat().st_size / 1024), 'KB')
    return out


if __name__ == '__main__':
    main()
