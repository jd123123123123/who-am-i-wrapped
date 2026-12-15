#!/usr/bin/env python3
"""Measure the photo choice: image tokens and how often the first photo is already right.

  python3 tools/fotos_messen.py answers.json --out messung/

Runs both ways on the same answers, one Commons request at a time:
  old  = 1.x: keyword search, no filter, one 24-photo contact sheet per answer (sizes computed, not drawn)
  new  = 2.1: depicts search + noise filter + ranking, one board for all answers

Writes messung/board-old.jpg and board-new.jpg (same layout, so a judge can compare them fairly),
messung/messung.json with the first title per answer, kept/dropped counts and the token sums.
Whether a first photo is right is judged by looking at the boards (blind, row by row), not by this script.
"""
import argparse, json, pathlib, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'who-am-i-wrapped' / 'scripts'))
import find_photo as F  # noqa: E402
import go as G  # noqa: E402
import series as S  # noqa: E402

OLD_SHEET = (6 * 260, 284)  # 1.x contact sheet: 6 columns of 260 px, rows of 284 px


def old_tokens(n):
    rows = max(1, -(-n // 6))
    return F.tokens(OLD_SHEET[0], rows * OLD_SHEET[1])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('answers'); ap.add_argument('--out', default='messung')
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    data = S.A.extract_json(pathlib.Path(a.answers).read_text(encoding='utf-8'))
    answers, _ = G.P.normalise(data)
    search = {G.P.ALIAS.get(k.lower(), k.lower()): v for k, v in (data.get('search') or data.get('suche') or {}).items()}
    cats = [c for c in G.P.KEYS if c in answers]
    t0 = time.time(); rows_old, rows_new, res = [], [], []
    for cat in cats:
        q = G.queries(cat, answers[cat], search)[0]
        old = F.search(q); time.sleep(1)  # 1.x: the agent's words, ranked by Quality image and portrait, no filter
        log = []
        new = G.candidates(cat, answers[cat], search, log)
        rows_old.append((cat, answers[cat], old)); rows_new.append((cat, answers[cat], new))
        res.append({'category': cat, 'answer': answers[cat], 'query': q, 'depicts': log[0]['depicts'] if log else None,
                    'old_first': old[0]['title'] if old else None, 'old_n': len(old), 'old_sheet_tokens': old_tokens(len(old)),
                    'new_first': new[0]['title'] if new else None, 'new_n': len(new),
                    'dropped': log[0]['dropped'] if log else []})
        print(f"{cat:8} old: {res[-1]['old_first']!s:.45}  new: {res[-1]['new_first']!s:.45}", flush=True)
    t_old = F.board(rows_old, out / 'board-old.jpg')
    t_new = F.board(rows_new, out / 'board-new.jpg')
    summary = {'answers': len(cats), 'seconds': round(time.time() - t0),
               'old_sheets_tokens': sum(r['old_sheet_tokens'] for r in res),
               'old_series_sheets_tokens': F.tokens(1872, 1398) + F.tokens(1872, 1316),
               'new_board_tokens': t_new, 'same_board_for_old_tokens': t_old,
               'dropped_by_filter': sum(len(r['dropped']) for r in res),
               'depicts_rows': sum(1 for r in res if r['depicts'])}
    (out / 'messung.json').write_text(json.dumps({'summary': summary, 'rows': res}, ensure_ascii=False, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
