#!/usr/bin/env python3
"""What one normal run puts in front of the model, old skill against new.

  python3 messen.py <skill-dir> <run-dir> [--check-quotes FILE] [--report]

Counts the bytes the model reads in the documented flow (SKILL.md, references it is told to read,
stdout of every command it runs, files it is told to read) and the image tokens of the two images it
looks at (one token per 28 x 28 patch). Tokens for text = bytes / 4, the same rough rule as
docs/vergleich-2026-12-16.md. run-dir holds plan.out, render.out and the work/ and posters/ folders of
a real run.
"""
import argparse, json, pathlib
from PIL import Image


def tokens(p):
    w, h = Image.open(p).size
    return -(-w // 28) * -(-h // 28)


ap = argparse.ArgumentParser()
ap.add_argument('skill'); ap.add_argument('run')
ap.add_argument('--check-quotes', help='stdout of series.py --check-quotes (old flow)')
ap.add_argument('--report', action='store_true', help='old flow: the model reads posters/report.json')
ap.add_argument('--prompt-ref', required=True, help='what the memory path reads: a file, or a captured stdout')
a = ap.parse_args()
skill, run = pathlib.Path(a.skill), pathlib.Path(a.run)
rows = [('SKILL.md', (skill / 'SKILL.md').stat().st_size)]
if a.check_quotes: rows.append(('series.py --check-quotes stdout', pathlib.Path(a.check_quotes).stat().st_size))
rows += [('go.py --plan stdout', (run / 'plan.out').stat().st_size), ('go.py render stdout', (run / 'render.out').stat().st_size)]
if a.report: rows.append(('Read posters/report.json', (run / 'posters' / 'report.json').stat().st_size))
text = sum(b for _, b in rows)
img = {'board.jpg': tokens(run / 'work' / 'board.jpg'), 'review.jpg': tokens(run / 'posters' / 'review.jpg')}
mem = pathlib.Path(a.prompt_ref).stat().st_size
print(json.dumps({'rows': rows, 'text_bytes': text, 'text_tokens_est': round(text / 4),
                  'memory_path_extra_bytes': mem, 'memory_path_extra_tokens_est': round(mem / 4),
                  'image_tokens': img, 'image_tokens_total': sum(img.values())}, indent=1))
