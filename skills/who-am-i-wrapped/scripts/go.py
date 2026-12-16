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

answers.json is the JSON from references/prompt.<lang>.md. Optional keys:
  "search":  {"film": "lone astronaut desert dusk", ...}   English Commons words per answer
  "handle":  "@name"
  "quotes_ok": ["city"]   quote categories the user approved although they hit the warning list
To swap one photo later: edit work/picks.json (or the search words), delete work/photos/<category>.jpg
and run again with --keep.

Both steps end with a NEXT block: what to look at and the exact command to run, so the agent does not
need to read report.json or run a separate quote check.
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


def rel(path):
    """A path as short as possible for the agent to read: relative to the working folder when it is inside it."""
    try: return str(pathlib.Path(path).resolve().relative_to(pathlib.Path.cwd().resolve()))
    except ValueError: return str(path)


def cmd(*args):
    """The command line for the next step, with the absolute script path (works from any folder)."""
    return ' '.join([f'python3 "{HERE / "go.py"}"', *args])


def quotes_block(data, quotes_ok, lang):
    """Every quote as it will appear, and which ones are held back (warning list or personal data)."""
    _, lines = S.quote_check(data, {'quotes_ok': quotes_ok}, True, lang)
    return lines


def summary(out, answers_arg, missing, held, tok):
    """The last check in a few lines: what report.json flags, and the command for each fix."""
    rep = json.loads((out / 'report.json').read_text(encoding='utf-8')) if (out / 'report.json').exists() else {}
    soft = sorted({k.split('/')[1].split('-', 1)[1].rsplit('.', 1)[0] for k, r in rep.items()
                   if isinstance(r, dict) and r.get('upscale', 0) > 1.25 and '/' in k})
    other = sorted({w for r in rep.values() if isinstance(r, dict) for w in r.get('warnings', []) if 'enlarged' not in w})
    lines = [f'NEXT: Read {out / "review.jpg"} once ({tok} image tokens). Fix a poster only when:',
             f'- the subject is cut or under the title: add "focus": "0.35,0.5" (x,y 0..1) to that photo in work/series.json, '
             f'then python3 "{HERE / "series.py"}" work/series.json --out {out}']
    if soft:
        lines.append(f'- soft (enlarged > 1.25x): {", ".join(soft)}. Pick another number in work/picks.json, delete '
                     f'work/photos/<category>.jpg, then {cmd(answers_arg, "--out", str(out), "--keep")}')
    lines += [f'! {w}' for w in other]
    if missing: lines.append(f'! reasons you still have to write: {", ".join(missing)} (add under "reasons", run again with --keep)')
    pd = rep.get('_personal_data_removed')
    if pd: lines.append('! personal data removed before rendering (tell the user; it is not on any image, caption or page): '
                        + ', '.join(f"{e['field']}/{e['category']} {e['kind']} {e['masked']}" for e in pd))
    sa = rep.get('_sharealike')
    if sa: lines.append(f'! CC BY-SA photos ({", ".join(sa)}): those posters are shared under CC BY-SA 4.0; caption.txt says so.')
    if held:
        lines.append(f'! held back: {", ".join(held)}. Tell the user; to show one after their OK add "quotes_ok": ["<category>"] '
                     f'to {answers_arg} and run {cmd(answers_arg, "--out", str(out), "--keep")}')
    lines.append(f'HAND OVER: {out / "story.html"} first (never Read it, ~10 MB), then the feed/ and story/ folders, '
                 f'paste {out / "caption.txt"} into your reply, one line with your choices (photos, reasons you wrote), held-back quotes. '
                 'Feed = one carousel in file order.')
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('answers'); ap.add_argument('--out', default='posters')
    ap.add_argument('--work', default='work', help='photos, candidates, board and picks (default: work/)')
    ap.add_argument('--plan', action='store_true', help='only search and write work/board.jpg + work/picks.json')
    ap.add_argument('--formats', default='feed,story'); ap.add_argument('--handle')
    ap.add_argument('--no-open', action='store_true', help='do not open posters/story.html in the browser')
    ap.add_argument('--keep', action='store_true', help='reuse photos already in work/photos')
    ap.add_argument('--quotes-ok', default='', help='comma-separated quote categories the user approved (same as "quotes_ok")')
    ap.add_argument('--no-quotes', action='store_true', help='leave out every quote everywhere')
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
    quotes_ok = list(data.get('quotes_ok') or []) + [q.strip() for q in a.quotes_ok.split(',') if q.strip()]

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
    if log:  # one line; the details stay in work/search-log.json
        few = [e['category'] for e in log if e['kept'] < 4]
        print(f"searched {len(log)} answers ({sum(1 for e in log if e['depicts'])} by Wikidata depicts), "
              f"dropped {sum(len(e['dropped']) for e in log)} posters/scans/maps before anyone looked"
              + (f"; few photos for: {', '.join(few)}" if few else ''))

    if a.plan:
        rows = [(c, answers[c], cands.get(c, [])) for c in cats]
        t = F.board(rows, work / 'board.jpg')
        for c in cats: picks.setdefault(c, 0)
        picks_f.write_text(json.dumps(picks, indent=1))
        qs = [] if a.no_quotes else quotes_block(data, quotes_ok, lang)
        if qs: print('Quotes as they will appear (show them to the user in the hand-over):', *qs, sep='\n')
        missing = [k for k in answers if not reasons.get(k)]
        print(f'NEXT: Read {rel(work / "board.jpg")} once ({t} image tokens, {len(rows)} rows of 4). {rel(picks_f)} holds 0 per row; '
              'change a number only where photo 0 is wrong: wrong subject; flat or catalogue shot; a face, logo or readable '
              'brand; subject not near the centre or upper half (text covers the bottom 40 %). Whole row wrong: new words under '
              f'"search", delete {rel(work)}/<category>/, run --plan again.'
              + (f' Write the missing reasons first: {", ".join(missing)}.' if missing else ''))
        print(f'THEN: {cmd(a.answers, "--out", a.out)}')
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
        if not (photo and photo.exists()): print(f'{cat:8} {answers[cat][:24]:24} no photo', flush=True)

    # 3. render
    missing = [k for k in answers if not reasons.get(k)]
    data['lang'] = lang
    spec = {'answers': data, 'formats': a.formats.split(','), 'photos': photos, 'quotes_ok': quotes_ok}
    if a.no_quotes: spec['quotes'] = False
    spec_path = work / 'series.json'; spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1, default=str))
    held = S.main([str(spec_path), '--out', a.out, '--quiet'])
    out = pathlib.Path(a.out)
    t = review(out, out / 'review.jpg')
    page = out / 'story.html'
    opened = False
    if page.exists() and not a.no_open:
        import story as ST
        opened = ST.open_in_browser(page)
    print(f'done in {time.time() - t0:.0f} s: {len(list((out / "feed").glob("*.jpg")))} feed, '
          f'{len(list((out / "story").glob("*.jpg")))} story images' + (', story.html opened in the browser' if opened else ''))
    print(*summary(out, a.answers, missing, held or [], t), sep='\n')


if __name__ == '__main__':
    main()
