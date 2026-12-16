#!/usr/bin/env python3
"""Render a whole series in one go, the same way every time.

  python series.py series.json --out posters/

series.json (paths are relative to the file):
  {"answers": "answers.json",                       # or the answers object inline
   "formats": ["feed", "story"],                    # optional; "tall" = 3:4 for the profile grid
   "cover": "word",                                 # optional: which photo the cover uses; false = no cover
   "photos": {
     "animal": {"file": "work/animal/photo.jpg", "focus": "0.35,0.5"},
     "city":   {"file": "my-copenhagen.jpg", "credit": "Photo: me"}
   }}

A photo entry may leave out credit: then the photo.json that find_photo.py wrote next to the
photo supplies it, with the source page. Categories without a photo get the plain dark poster.

Writes, ready to post:
  feed/01-film.jpg ...   carousel slides in order (00-cover.jpg first)
  story/01-film.jpg ...  one story per answer
  sheet.jpg              the whole series at a glance
  feed/11-summary.jpg    closing slide "Woran <KI> das festmacht" (quotes, or reasons without quotes)
  caption.txt            caption with the credit block that CC BY / BY-SA require
  report.json            per poster: crop, upscale factor, contrast fixes, warnings
  quotes.txt             every quote as it will be shown, with warnings, for checking before posting

Quotes ("moment" per answer) are printed before anything is rendered. Quotes that hit the warning
list (health, money, relationships, addresses, work) are left out unless the spec lists them under
"quotes_ok": ["film", ...]. --no-quotes (or "quotes": false in series.json) leaves out every quote.
--check-quotes only prints the list and stops.
"""
import argparse, json, pathlib, sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import poster as P  # noqa: E402
import answers as A  # noqa: E402
import find_photo as F  # noqa: E402

TEXT = {
    'en': {'intro': 'I asked {ki} who I am. Ten questions, one word each.',
           'try': 'Try it yourself: ask {ki} "Which film, animal and city am I?", ideally with memory turned on.',
           'photos': 'Photos:', 'own': 'own photo',
           'changes': 'Photos cropped, toned and set with text.',
           'sa': 'The posters with a CC BY-SA photo ({cats}) are shared under CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/',
           'stable': 'Stable mode: {ki} rated ten traits, the answers come from a fixed catalogue ({cat}, Wikidata CC0).'},
    'de': {'intro': 'Ich hab {ki} gefragt, wer ich bin. Zehn Fragen, je ein Wort.',
           'try': 'Probier es selbst: Frag {ki} „Welcher Film, welches Tier, welche Stadt bin ich?“, am besten mit eingeschalteter Erinnerung.',
           'photos': 'Fotos:', 'own': 'eigenes Foto',
           'changes': 'Fotos zugeschnitten, im Ton angepasst und mit Text versehen.',
           'sa': 'Die Poster mit einem CC-BY-SA-Foto ({cats}) stehen unter CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/deed.de',
           'stable': 'Stabil-Modus: {ki} hat zehn Merkmale bewertet, die Antworten kommen aus einem festen Katalog ({cat}, Wikidata CC0).'},
}
NAMES = {'en': {k: v[1].replace(' {year}', '').title() for k, v in P.LABELS['en'].items() if k in P.KEYS},
         'de': {k: v[1].replace(' {year}', '').title() for k, v in P.LABELS['de'].items() if k in P.KEYS}}


def load(spec_path):
    spec_path = pathlib.Path(spec_path).resolve(); base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding='utf-8')); spec['_base'] = str(base)
    data = spec['answers']
    if isinstance(data, str): data = A.extract_json((base / data).read_text(encoding='utf-8')) or {}
    photos = {}
    for k, e in (spec.get('photos') or {}).items():
        k = P.ALIAS.get(k.lower(), k.lower())
        e = {'file': e} if isinstance(e, str) else dict(e)
        f = (base / e['file']).resolve(); e['file'] = f
        meta = next((m for m in (f.with_suffix('.json'), f.parent / 'photo.json') if m.exists()), None)
        if meta:
            m = json.loads(meta.read_text(encoding='utf-8'))
            e.setdefault('credit', m.get('credit', '')); e.setdefault('page', m.get('page', ''))
            e.setdefault('license', m.get('license', '')); e.setdefault('author', m.get('author', ''))
        photos[k] = e
    return spec, data, photos


def cover(data, photos, order, fmt, lang, spec):
    """Carousel cover, a poster like the others: one photo, the question as the title and all
    ten answers as the cast. The photo is spec["cover"] (a category or a file), else the
    word-of-the-year photo, else the first one."""
    pick = spec.get('cover')
    if isinstance(pick, str) and P.ALIAS.get(pick, pick) in photos: e = photos[P.ALIAS.get(pick, pick)]
    elif isinstance(pick, dict): e = {**pick, 'file': pathlib.Path(spec['_base']) / pick['file']}
    else: e = photos.get('word') or next((photos[k] for k in order if k in photos), {})
    return P.render(data, order[0], e.get('file'), e.get('credit', ''), fmt, 2, P.parse_focus(e.get('focus')), lang, None, cover=True)


def quote_check(data, spec, quotes, lang):
    """Which quotes appear, after shortening and the warning list. Returns (moments to use, lines to print)."""
    p = P.parsed(data)
    ok = {P.ALIAS.get(k, k) for k in (spec.get('quotes_ok') or [])}
    use, lines = {}, []
    for k, text, flags in A.quote_review(p, lang):
        if not quotes:
            lines.append(f'  {k:8} (Zitat weggelassen)'); continue
        hits = A.pii(text)
        if hits:  # personal data: never shown, whatever quotes_ok says
            lines.append(f'  {k:8} ! BLOCKED, personal data ({", ".join(sorted({h[0] for h in hits}))}): {A.redact(text, hits)}'); continue
        if flags and k not in ok:
            lines.append(f'  {k:8} ! NICHT GEZEIGT, prüfen ({", ".join(flags)}): {text}'); continue
        use[k] = text
        lines.append(f'  {k:8} {"! geprüft, wird gezeigt: " if flags else ""}{text}')
    return use, lines


def sharealike(photos, order):
    """Categories whose photo is CC BY-SA (from the licence in photo.json, or in the credit line)."""
    return [k for k in order if k in photos and (F.sharealike(photos[k].get('license'))
                                                   or 'CC BY-SA' in str(photos[k].get('credit', '')).upper())]


def caption(data, photos, order, lang):
    t = TEXT[lang]; p = P.parsed(data); answers = p['answers']; ki = A.ki_name(p)
    lines = [t['intro'].format(ki=ki), '']
    lines += [f'{NAMES[lang][k]}: {answers[k]}' for k in order]
    lines += ['', t['try'].format(ki=ki)]
    if p.get('modus') == 'stabil' and p.get('katalog'): lines += [t['stable'].format(ki=ki, cat=p['katalog'])]
    credited = [k for k in order if k in photos]
    if credited:
        lines += ['', t['photos']]
        for k in credited:
            e = photos[k]
            who = e.get('credit') or t['own']
            for pre in ('Photo: ', 'Foto: '): who = who.removeprefix(pre)
            lines.append(f"{NAMES[lang][k]}: {who}" + (f" {e['page']}" if e.get('page') else ''))
        if any(photos[k].get('page') or photos[k].get('license') for k in credited): lines.append(t['changes'])
        sa = sharealike(photos, order)
        if sa: lines.append(t['sa'].format(cats=', '.join(NAMES[lang][k] for k in sa)))
    if p.get('handle'): lines += ['', p['handle']]
    return '\n'.join(lines) + '\n'


def sheet(paths, out, cols=5, tw=360):
    ims = [Image.open(p) for p in paths]
    th = round(tw * ims[0].height / ims[0].width); rows = -(-len(ims) // cols)
    s = Image.new('RGB', (cols * (tw + 12) + 12, rows * (th + 12) + 12), (230, 226, 218))
    for i, im in enumerate(ims): s.paste(im.resize((tw, th), Image.LANCZOS), (12 + (i % cols) * (tw + 12), 12 + (i // cols) * (th + 12)))
    s.save(out, quality=88)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec'); ap.add_argument('--out', default='posters')
    ap.add_argument('--png', action='store_true', help='also keep 2160 px PNGs')
    ap.add_argument('--no-quotes', action='store_true', help='Zitate weglassen: no quote on any image or in any file')
    ap.add_argument('--check-quotes', action='store_true', help='only print the quotes as they would appear, render nothing')
    ap.add_argument('--no-html', action='store_true', help='skip story.html (the tap-through story page)')
    ap.add_argument('--quiet', action='store_true', help='print only the quotes and warnings, not every file (go.py uses this)')
    a = ap.parse_args(argv)
    spec, data, photos = load(a.spec)
    p = P.parsed(data)
    answers = p['answers']
    lang = p['lang']
    quotes = not a.no_quotes and spec.get('quotes', True) is not False and p.get('quotes', True)
    use, lines = quote_check(data, spec, quotes, lang)
    held = [k for k, text, flags in A.quote_review(p, lang) if quotes and flags and k not in use and not A.pii(text)]
    say = (lambda *x, **k: None) if a.quiet else print
    if lines and not a.quiet:
        print('Zitate (vor dem Posten prüfen):' if lang == 'de' else 'Quotes (check before posting):')
        print('\n'.join(lines))
    if a.check_quotes: return held
    # From here on only the checked quotes exist: posters, summary, caption and report see nothing else.
    # Personal data (e-mail, phone, API key, IBAN, card number) is removed from every text field as well.
    p, pii = A.scrub(p)
    use = {k: v for k, v in use.items() if k in p['moments']}
    p['moments'] = use
    if not quotes: pii = [e for e in pii if e[0] != 'moments']
    for field, cat, kind, masked in pii:
        print(f'! personal data removed from {field}/{cat}: {kind} {masked}' + (' (quote left out)' if field == 'moments' else ' (replaced with […])'))
    data = dict(p, quotes=bool(use))
    order = [P.ALIAS.get(k, k) for k in spec.get('order', P.KEYS)]
    order = [k for k in order if k in answers]
    fmts = spec.get('formats', ['feed', 'story'])
    out = pathlib.Path(a.out); report = {}; made_by = {}
    for fmt in fmts:
        d = out / fmt; d.mkdir(parents=True, exist_ok=True); made = []
        if spec.get('cover', True) is not False and fmt != 'story':
            p0 = d / '00-cover.jpg'; P.save_instagram(cover(data, photos, order, fmt, lang, spec), p0); made.append(p0)
        for i, k in enumerate(order, 1):
            e = photos.get(k, {}); rep = {}
            focus = P.parse_focus(e.get('focus'))
            img = P.render(data, k, e.get('file'), e.get('credit', ''), fmt, 2, focus, lang, rep, quotes=quotes)
            split = fmt == 'story' and rep.get('title_top', 9999) < P.DETAIL_SPLIT * P.FORMATS[fmt][1] and \
                (rep['texts'].get('explanation') or rep['texts'].get('moment'))
            if split:  # too much text for one story: poster without the long texts, then a "why" frame
                rep = {'split': 'explanation and quote moved to the why frame'}
                img = P.render(data, k, e.get('file'), e.get('credit', ''), fmt, 2, focus, lang, rep, quotes=quotes, detail=False)
            pp = d / f'{i:02d}-{k}.jpg'; P.save_instagram(img, pp); made.append(pp)
            if split:
                drep = {}
                dp = d / f'{i:02d}-{k}-why.jpg'
                P.save_instagram(P.render_detail(data, k, e.get('file'), fmt, 2, focus, lang, quotes, drep), dp); made.append(dp)
                report[f'{fmt}/{dp.name}'] = drep; say(dp)
            if a.png: img.save(pp.with_suffix('.png'), optimize=True)
            warn = []
            if rep.get('upscale', 0) > 1.25: warn.append(f'photo enlarged {rep["upscale"]}x: use a larger photo')
            if not e.get('file'): warn.append('no photo')
            elif not e.get('credit'): warn.append('no credit: add one unless it is your own photo')
            if rep.get('moment_skipped'): warn.append('quote too long for the feed poster (it is on the story)')
            rep['warnings'] = warn; report[f'{fmt}/{pp.name}'] = rep
            say(pp, *(f'  ! {w}' for w in warn), sep='\n' if warn else '')
        if fmt != 'story' and spec.get('summary', True) is not False and (use or p['reasons']):
            pick = spec.get('summary_photo', 'word')
            e = photos.get(P.ALIAS.get(pick, pick)) or {}
            rep = {}
            pp = d / f'{len(order) + 1:02d}-summary.jpg'
            P.save_instagram(P.render_summary(data, fmt, 2, lang, quotes, e.get('file'), rep), pp); made.append(pp)
            report[f'{fmt}/{pp.name}'] = rep; say(pp)
        sheet(made, out / f'sheet-{fmt}.jpg'); made_by[fmt] = made
    cap = caption(data, photos, order, lang)
    (out / 'caption.txt').write_text(cap, encoding='utf-8')
    if not a.no_html:  # the rendered posters plus the checked data only: held-back quotes never reach the file
        import story as ST
        credits = [f"{NAMES[lang][k]}: {photos[k].get('credit') or TEXT[lang]['own']}" + (f" {photos[k]['page']}" if photos[k].get('page') else '')
                   for k in order if k in photos]
        sa = sharealike(photos, order)
        if sa: credits.append(TEXT[lang]['sa'].format(cats=', '.join(NAMES[lang][k] for k in sa)))
        year = p.get('year') or __import__('datetime').date.today().year
        say(ST.build(data, order, lang, cap, credits, made_by, out / 'story.html', NAMES[lang], spec.get('accent', '#2633F2'), year))
    if p.get('katalog'): report['_katalog'] = p['katalog']
    report['_quotes'] = 'on' if use else 'off'
    if pii: report['_personal_data_removed'] = [{'field': f, 'category': c, 'kind': k, 'masked': m} for f, c, k, m in pii]
    sa = sharealike(photos, order)
    if sa: report['_sharealike'] = sa  # these posters are adaptations of CC BY-SA photos: share them under CC BY-SA 4.0
    (out / 'report.json').write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str), encoding='utf-8')
    (out / 'quotes.txt').write_text('\n'.join(lines) + '\n' if lines else '', encoding='utf-8')
    say(out / 'caption.txt')
    return held


if __name__ == '__main__':
    main()
