#!/usr/bin/env python3
"""Zip the skill for upload to Claude (claude.ai → Settings → Capabilities → Skills) or ChatGPT (Skills → Upload).
Run: python tools/package_skill.py  ->  dist/who-am-i-wrapped.zip"""
import pathlib, zipfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'who-am-i-wrapped'
out = ROOT / 'dist' / 'who-am-i-wrapped.zip'; out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(SKILL.rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts and f.name != '.DS_Store':
            z.write(f, pathlib.Path('who-am-i-wrapped') / f.relative_to(SKILL))
print(out, round(out.stat().st_size / 1024), 'KB')
