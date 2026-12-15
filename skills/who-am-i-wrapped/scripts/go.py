#!/usr/bin/env python3
"""Answers in, finished series out, with as few image tokens as possible.

  python3 go.py answers.json --plan      # search, filter, rank; writes work/board.jpg + work/picks.json
  python3 go.py answers.json             # downloads the picks and renders everything

Photo choice is the only step that needs eyes, so it costs the agent one small image:
  1. For every answer the script searches Wikimedia Commons (free licences, one request at a time).
     If the answer is a known animal, city, weather, season or drink, it searches by the Commons
     "depicts" statement for its Wikidata item, so a wolf means the animal, not a helicopter or a
     roller coaster that happens to be called Wolf.
  2. Files whose title or categories say poster, scan, map, logo, artwork, statue ... are dropped
     before anyone looks (find_photo.noise), and the rest is ranked: depicts match, Quality image,
     fills feed and story without enlarging, portrait.
  3. work/board.jpg shows the best four per answer, one row each (about 1,300 image tokens for
     all ten). work/picks.json holds the default pick per answer (0 = first in its row). Change a
     number only where the first photo is wrong, then run without --plan.
  4. After rendering, posters/review.jpg shows every feed post and story small, side by side
     (about 1,000 image tokens) for the last check.

Without --plan the first ranked photo is taken for every answer, so "go" alone also works.

answers.json is the JSON from references/prompt.md. Optional keys:
  "search":  {"film": "lone astronaut desert dusk", ...}   English Commons words per answer
  "handle":  "@name"
To swap one photo later: edit work/picks.json (or the search words), delete work/photos/<category>.jpg
and run again with --keep.
"""
import argparse, gzip, json, pathlib, re, sys, time, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import find_photo as F  # noqa: E402
import poster as P  # noqa: E402
import series as S  # noqa: E402

# Used only when answers.json has no "search" entry for a category.
FALLBACK = {'film': 'cinematic landscape dusk', 'song': 'city lights night long exposure',
            'colour': '{a} abstract light', 'scent': '{a}', 'drink': '{a} glass', 'word': '{a} landscape'}
# Categories where the answer is a real thing with a Wikidata item that Commons photos are tagged with.
# Never film or song: their "depicts" photos are stills, posters and portraits, which are not free to post.
DEPICTS = ('animal', 'city', 'weather', 'season', 'drink')
NEED = [(2160, 2700), (2160, 3840)]  # feed and story at render scale 2
CATALOG = HERE.parent / 'assets' / 'katalog' / 'v1'


def enlarge(c, width=3840):
    """How much the photo would be enlarged in the worse of the two formats."""
    w = min(c['width'], width); h = c['height'] * w / c['width']
    return max(max(W / w, H / h) for W, H in NEED)


def rank(cands):
    """Best first. Source order wins (the agent's own words, then depicts, then the bare answer),
    then no panorama (useless for 4:5 and 9:16), Quality image, big enough for the story crop, portrait."""
    return sorted(cands, key=lambda c: (c.get('source', 0), c['width'] > 2.2 * c['height'], not c.get('quality'),
                                        enlarge(c) > 1.25, c['height'] < c['width'] * 0.9))


_qids = {}
# A Wikidata search hit counts only if its description says it is that kind of thing:
# "Wolf" first finds a family name, "Fuchs" a constellation, "Lisbon" an episode of The Crown.
KIND = {'animal': r'\b(mammals?|birds?|fish|reptiles?|amphibians?|insects?|animals?|spiders?|molluscs?)\b|breed of',
        'city': r'city|capital|municipality|town|metropolis|commune',
        'weather': r'weather|storm|phenomenon|precipitation|wind|fog|rain|snow|cloud',
        'season': r'season', 'drink': r'drink|beverage|coffee|tea|cocktail|wine|beer|juice|liqueur'}


def qid(cat, answer, online=False):
    """Wikidata item of the answer: first from the bundled catalogue (offline), then, with online=True,
    the best Wikidata search hit whose description matches the category."""
    if cat not in DEPICTS: return None
    if cat not in _qids:
        f = CATALOG / f'{cat}.json.gz'
        rows = json.loads(gzip.decompress(f.read_bytes()))['eintraege'] if f.exists() else []
        _qids[cat] = {n.casefold(): r[0] for r in rows for n in (r[1], r[2]) if n and re.fullmatch(r'Q\d+', r[0])}
    key = answer.strip().casefold()
    if key in _qids[cat] or not online: return _qids[cat].get(key)
    for lang in ('en', 'de'):
        url = 'https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(
            {'action': 'wbsearchentities', 'search': answer, 'language': lang, 'type': 'item', 'limit': 5, 'format': 'json'})
        b = F.fetch(url, tries=2)
        try: hits = json.loads(b).get('search', []) if b else []
        except ValueError: hits = []
        for e in hits:
            if re.search(KIND[cat], e.get('description', ''), re.I):
                _qids[cat][key] = e['id']
                return e['id']
    _qids[cat][key] = None
    return None


def queries(cat, answer, search):
    q = [search.get(cat)] if search.get(cat) else []
    if cat not in ('film', 'song'): q.append(answer)
    q.append(FALLBACK.get(cat, '{a}').format(a=answer))
    return list(dict.fromkeys(x for x in q if x))


def candidates(cat, answer, search, log):
    """Ranked, filtered candidates for one answer; asks Commons one request at a time.

    Measured on real answers (tools/fotos_messen.py): when the agent wrote good search words, they beat
    the depicts search (Copenhagen: "Nyhavn" gives the harbour, depicts gives a weather vane). When the
    answer is searched as it is, depicts beats keywords (Wolf: the animal, not the helicopter). So the
    agent's words go first and depicts is the safety net; without words, depicts goes first."""
    item, found, dropped = qid(cat, answer, online=True), [], []
    words = search.get(cat)
    plan = ([(words, None)] if words else []) + ([('', item)] if item else []) + \
           [(q, None) for q in queries(cat, answer, search) if q != words]
    for src, (q, d) in enumerate(plan):
        ask = lambda: F.search(q, depicts=d, category=cat, dropped=dropped)
        try: got = ask()
        except RuntimeError:
            time.sleep(30)  # one patient retry when Commons is busy
            try: got = ask()
            except RuntimeError: got = []
        time.sleep(1)  # Commons rate-limits bursts
        seen = {c['title'] for c in found}
        found += [dict(c, source=src) for c in got if c['title'] not in seen]
        if len(found) >= 8: break
    log.append({'category': cat, 'answer': answer, 'depicts': item, 'kept': len(found), 'dropped': dropped})
    return rank(found)


def review(out, path, w=150):
    """Every feed post and story small, in two rows: the last check costs about 1,000 image tokens."""
    from PIL import Image
    rows = [sorted((out / f).glob('*.jpg')) for f in ('feed', 'story')]
    rows = [[p for p in r if '-why' not in p.name] for r in rows if r]
    if not rows: return 0
    ims = [[Image.open(p) for p in r] for r in rows]
    hs = [round(w * r[0].height / r[0].width) for r in ims]
    cols = max(len(r) for r in ims)
    s = Image.new('RGB', (cols * (w + 4) + 4, sum(h + 4 for h in hs) + 4), (230, 226, 218)); y = 4
    for r, h in zip(ims, hs):
        for i, im in enumerate(r): s.paste(im.resize((w, h), Image.LANCZOS), (4 + i * (w + 4), y))
        y += h + 4
    s.save(path, quality=85)
    return F.tokens(*s.size)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('answers'); ap.add_argument('--out', default='posters')
    ap.add_argument('--work', default='work', help='photos, candidates, board and picks (default: work/)')
    ap.add_argument('--plan', action='store_true', help='only search and write work/board.jpg + work/picks.json')
    ap.add_argument('--formats', default='feed,story'); ap.add_argument('--handle')
    ap.add_argument('--no-open', action='store_true', help='do not open posters/story.html in the browser')
    ap.add_argument('--keep', action='store_true', help='reuse photos already in work/photos')
    a = ap.parse_args(argv)
    t0 = time.time()
    src = pathlib.Path(a.answers).resolve()
    data = S.A.extract_json(src.read_text(encoding='utf-8')) if hasattr(S, 'A') else json.loads(src.read_text(encoding='utf-8'))
    if a.handle: data['handle'] = a.handle
    answers, reasons = P.normalise(data)
    lang = data.get('lang') or ('de' if 'antworten' in data else 'en')
    search = {P.ALIAS.get(k.lower(), k.lower()): v for k, v in (data.get('search') or data.get('suche') or {}).items()}
    work = pathlib.Path(a.work).resolve(); work.mkdir(parents=True, exist_ok=True)
    picks_f = work / 'picks.json'
    picks = json.loads(picks_f.read_text()) if picks_f.exists() else {}
    cats = [c for c in P.KEYS if c in answers]

    # 1. candidates (cached per category, so a second run does not ask Commons again)
    cands, log = {}, []
    for cat in cats:
        f = work / cat / 'candidates.json'
        if f.exists():
            cands[cat] = json.loads(f.read_text()); continue
        if a.keep and (work / 'photos' / f'{cat}.jpg').exists(): continue
        cands[cat] = candidates(cat, answers[cat], search, log)
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(cands[cat], ensure_ascii=False, indent=1))
    if log: (work / 'search-log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1))
    for e in log:
        print(f"{e['category']:8} {e['answer'][:24]:24} {'depicts ' + e['depicts'] if e['depicts'] else 'keywords':16} "
              f"kept {e['kept']:2}, dropped {len(e['dropped'])}" + (f" ({', '.join(sorted({w for _, w in e['dropped']}))})" if e['dropped'] else ''))

    if a.plan:
        rows = [(c, answers[c], cands.get(c, [])) for c in cats]
        t = F.board(rows, work / 'board.jpg')
        for c in cats: picks.setdefault(c, 0)
        picks_f.write_text(json.dumps(picks, indent=1))
        print(f'{work / "board.jpg"}: {len(rows)} rows, {t} image tokens. Picks in {picks_f} (0 = first photo in the row).')
        return

    # 2. download the picks
    photos = {}
    for cat in cats:
        photo = work / 'photos' / f'{cat}.jpg'
        if not (a.keep and photo.exists()):
            cs = cands.get(cat) or []
            i = int(picks.get(cat, 0))
            order = ([cs[i]] if 0 <= i < len(cs) else []) + [c for j, c in enumerate(cs) if j != i]
            photo = next((p for p in (F.download(c, work / 'photos', cat, lang=lang) for c in order[:3]) if p), None)
            time.sleep(1)
        if photo and photo.exists(): photos[cat] = {'file': str(photo)}
        print(f'{cat:8} {answers[cat][:24]:24} {json.loads(photo.with_suffix(".json").read_text())["title"][:50] if photo and photo.with_suffix(".json").exists() else "no photo"}', flush=True)

    # 3. render
    missing = [k for k in answers if not reasons.get(k)]
    data['lang'] = lang
    spec = {'answers': data, 'formats': a.formats.split(','), 'photos': photos}
    spec_path = work / 'series.json'; spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1, default=str))
    S.main([str(spec_path), '--out', a.out])
    out = pathlib.Path(a.out)
    t = review(out, out / 'review.jpg')
    if missing: print(f'! no reason line for: {", ".join(missing)} (add them under "reasons" and run again with --keep)')
    print(f'done in {time.time() - t0:.0f} s. Last check: {out / "review.jpg"} ({t} image tokens)')
    page = out / 'story.html'
    if page.exists():
        import story as ST
        opened = False if a.no_open else ST.open_in_browser(page)
        print(f'story page: {page}' + (' (opened in the browser)' if opened else ''))


if __name__ == '__main__':
    main()
