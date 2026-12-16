#!/usr/bin/env python3
"""Find an openly licensed background photo on Wikimedia Commons, without an API key.

Two steps, because the best photo has to be picked by eye (keyword search alone returns
actors, buildings and sailboats named "Wolf"):

  1. search: list candidates and write a numbered contact sheet
     python find_photo.py search "wolf snow forest" --out work/
     -> work/candidates.json, work/sheet.jpg

  2. get: download one candidate and print the credit line for the poster
     python find_photo.py get work/candidates.json 4 --out work/
     -> work/photo.jpg, work/photo.json (author, licence, source page); --name animal -> animal.jpg

Only CC0, public domain, CC BY and CC BY-SA images of at least 1600 px are kept.
By default the search is limited to Commons "Quality images", which are reviewed by the
community and look far better; pass --all to search every file.
"""
import argparse, io, json, pathlib, re, sys, time, urllib.parse, urllib.request

API = 'https://commons.wikimedia.org/w/api.php'
VERSION = '3.2.0'  # same as SKILL.md metadata and plugin.json (tests/test_skill_meta.py checks it)
UA = {'User-Agent': f'who-am-i-wrapped/{VERSION} (https://github.com/jd123123123123/who-am-i-wrapped)'}
FREE = re.compile(r'^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)', re.I)


def fetch(url, tries=5):
    for t in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception:
            time.sleep(2 + 3 * t)  # Commons rate-limits bursts; back off and retry
    return None


def thumb(url, w):
    url = url.split('?')[0]
    name = url.rsplit('/', 1)[1]
    return url.replace('/wikipedia/commons/', '/wikipedia/commons/thumb/') + f'/{w}px-{name}'


# Files whose title or categories say they are not a photo of the thing itself: posters, scans,
# maps, logos, artworks. Checked before anything is shown, so no image tokens are spent on them.
NOT_A_PHOTO = re.compile(r'\b(posters?|lobby cards?|title cards?|logos?|maps?|book|books|pages?|scans?|stamps?|coats? of arms|'
                         r'diagrams?|charts?|drawings?|illustrations?|engravings?|lithographs?|paintings?|artworks?|newspapers?|'
                         r'magazines?|covers?|banknotes?|coins?|documents?|manuscripts?|postcards?|advertisements?|screenshots?|'
                         r'sculptures?|statues?|figurines?|toys?|mascots?|signs?|plaques?|text|letters?|heraldry|clip ?art|'
                         r'satellite (?:images?|imagery|photos?|pictures?|views?)|images? from space|earth observatory|MODIS|weather vanes?|micrographs?)\b', re.I)
# Proper names on Commons are often borrowed: a helicopter, a roller coaster and a hockey team are all called "Wolf".
# For a living or natural subject, files filed under these are the wrong thing.
NOT_NATURE = re.compile(r'\b(aircraft|helicopters?|aeroplanes?|airplanes?|ships?|boats?|locomotives?|trains?|cars?|trucks?|tanks?|'
                        r'vehicles?|roller coasters?|amusement rides?|lift hill|rides?|teams?|sports?|football|hockey|bands?|'
                        r'musicians?|buildings?|restaurants?|hotels?|brands?|products?)\b', re.I)
NATURE = {'animal', 'weather', 'season'}


def noise(c, category=None):
    """Why candidate c is probably not a usable photo of the answer, or '' if it looks fine."""
    text = ' '.join([c.get('title', '')] + c.get('categories', []))
    m = NOT_A_PHOTO.search(text)
    if m: return m.group(0).lower()
    if category in NATURE and not c.get('depicts'):
        m = NOT_NATURE.search(text)
        if m: return m.group(0).lower()
    return ''


GOOD = ('Category:Quality images', 'Category:Featured pictures on Wikimedia Commons', 'Category:Valued images sorted by promotion date')


def search(query, quality=True, limit=24, depicts=None, category=None, dropped=None):
    """Free-licence photos for query, best first. A plain full-text search is fast; the
    incategory: filter often gets "search backend too busy", so Quality / Featured / Valued
    images are recognised by their categories instead and ranked first (quality=False keeps
    the search order)."""
    found, seen = [], set()
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6, 'gsrlimit': 50,
              'gsrsearch': (f'haswbstatement:P180={depicts} ' if depicts else '') + f'{query} filetype:bitmap', 'prop': 'imageinfo|categories', 'iiprop': 'url|size|mime|extmetadata',
              'iiurlwidth': 360, 'clcategories': '|'.join(GOOD), 'cllimit': 'max'}
    data = {}
    for t in range(6):
        b = fetch(API + '?' + urllib.parse.urlencode(params))
        data = json.loads(b) if b else {'error': 'no response'}
        if 'error' not in data: break
        time.sleep(5 + 5 * t)  # "search backend too busy" or rate limit: wait and retry
    if 'error' in data:
        raise RuntimeError('Wikimedia Commons is busy or rate-limiting right now')
    pages = sorted((data.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    for p in pages:
        if 'imageinfo' not in p: continue
        info = p['imageinfo'][0]; meta = info.get('extmetadata', {})
        lic = meta.get('LicenseShortName', {}).get('value', '')
        if p['title'] in seen or not FREE.match(lic) or info['width'] < 1600: continue
        if info.get('mime', 'image/jpeg') != 'image/jpeg': continue  # photos are JPEGs; PNG/TIFF/GIF are mostly scans and graphics
        seen.add(p['title'])
        author = re.sub(r'<[^>]+>', '', meta.get('Artist', {}).get('value', '')).strip()
        found.append({'title': p['title'].removeprefix('File:'), 'url': info['url'].split('?')[0], 'thumb': info['thumburl'],
                      'width': info['width'], 'height': info['height'], 'license': lic,
                      'author': re.sub(r'\s+', ' ', author)[:80] or 'unknown', 'page': info['descriptionurl'],
                      'quality': bool(p.get('categories')), 'depicts': depicts or '',
                      'categories': [x for x in meta.get('Categories', {}).get('value', '').split('|') if x][:40]})
    if category is not None:  # drop posters, scans, borrowed names before anyone looks
        keep = []
        for c in found:
            why = noise(c, category)
            if why and dropped is not None: dropped.append((c['title'], why))
            if not why: keep.append(c)
        found = keep
    # Quality-rated photos first (if asked), then portrait ones: they survive both the 4:5 and the 9:16 crop.
    found.sort(key=lambda c: ((quality and not c['quality']), c['height'] < c['width'] * 0.9))
    return found[:limit]


def lookup(ref):
    """Metadata for one Commons file, given as 'File:Name.jpg', a commons.wikimedia.org link or a ?curid= link."""
    ref = urllib.parse.unquote(ref.strip())
    params = {'action': 'query', 'format': 'json', 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata', 'iiurlwidth': 360}
    m = re.search(r'curid=(\d+)', ref)
    if m: params['pageids'] = m.group(1)
    else:
        title = ref.split('/wiki/')[-1].split('?')[0].replace('_', ' ')
        params['titles'] = title if title.lower().startswith('file:') else 'File:' + title
    data = json.loads(fetch(API + '?' + urllib.parse.urlencode(params)) or b'{}')
    p = next(iter((data.get('query') or {}).get('pages', {}).values()), {})
    if 'imageinfo' not in p: sys.exit(f'not found on Wikimedia Commons: {ref}')
    info = p['imageinfo'][0]; meta = info.get('extmetadata', {})
    lic = meta.get('LicenseShortName', {}).get('value', '')
    if not FREE.match(lic): sys.exit(f'licence {lic!r} is not free enough (need CC0, public domain, CC BY or CC BY-SA)')
    author = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', meta.get('Artist', {}).get('value', ''))).strip()
    return {'title': p['title'].removeprefix('File:'), 'url': info['url'].split('?')[0], 'thumb': info['thumburl'],
            'width': info['width'], 'height': info['height'], 'license': lic, 'author': author[:80] or 'unknown',
            'page': info['descriptionurl']}


def sheet(cands, path):
    from PIL import Image, ImageDraw
    cols, size = 6, 260
    rows = max(1, (len(cands) + cols - 1) // cols)
    img = Image.new('RGB', (cols * size, rows * (size + 24)), 'white'); d = ImageDraw.Draw(img)
    # Small thumbnails, three at a time: fast, and gentle enough for Commons' rate limit.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: thumbs = list(ex.map(lambda c: fetch(c['thumb'], tries=3), cands))
    for i, (c, b) in enumerate(zip(cands, thumbs)):
        x, y = (i % cols) * size, (i // cols) * (size + 24)
        if b:
            try:
                t = Image.open(io.BytesIO(b)).convert('RGB'); t.thumbnail((size - 6, size - 6))
                img.paste(t, (x + (size - t.width) // 2, y + (size - t.height) // 2))
            except Exception:
                pass
        orient = 'portrait' if c['height'] > c['width'] else 'landscape'
        d.text((x + 4, y + size + 6), f"{i}  {c['license']}  {orient}", fill='black')
    img.save(path, quality=85)


FONT = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'fonts' / 'Inter-Bold.ttf'


def board(rows, path, per=4, cell=140, label=96):
    """One small contact sheet for a whole series: a row per answer, its best `per` candidates.
    rows = [(category, answer, candidates)]. Claude checks every answer in a single image instead
    of ten sheets: about 1,300 image tokens for ten rows, versus about 2,300 for one 24-photo sheet.
    Returns the image token cost (one token per 28 x 28 pixel patch)."""
    from PIL import Image, ImageDraw, ImageFont
    from concurrent.futures import ThreadPoolExecutor
    try: font = ImageFont.truetype(str(FONT), 13); small = ImageFont.truetype(str(FONT), 11)
    except OSError: font = small = ImageFont.load_default()
    h = cell + 14
    img = Image.new('RGB', (label + per * cell, len(rows) * h), 'white'); d = ImageDraw.Draw(img)
    jobs = [(r, i, c) for r, (_, _, cands) in enumerate(rows) for i, c in enumerate(cands[:per])]
    with ThreadPoolExecutor(3) as ex: thumbs = list(ex.map(lambda j: fetch(j[2]['thumb'], tries=3) if j[2].get('thumb') else None, jobs))
    for r, (cat, answer, _) in enumerate(rows):
        d.text((6, r * h + 6), cat, fill='black', font=font)
        d.text((6, r * h + 24), answer[:14], fill=(90, 90, 90), font=small)
        if r: d.line([(0, r * h - 1), (img.width, r * h - 1)], fill=(200, 200, 200))
    for (r, i, c), b in zip(jobs, thumbs):
        x, y = label + i * cell, r * h
        if b:
            try:
                t = Image.open(io.BytesIO(b)).convert('RGB'); t.thumbnail((cell - 4, cell - 4))
                img.paste(t, (x + (cell - t.width) // 2, y + 2 + (cell - 4 - t.height) // 2))
            except Exception:
                pass
        d.text((x + 3, y + cell - 1), str(i), fill='black', font=small)
    img.save(path, quality=82)
    return tokens(*img.size)


def tokens(w, h):
    """Image tokens Claude spends on a w x h picture (one per 28 x 28 patch; larger pictures are scaled down first)."""
    return -(-w // 28) * -(-h // 28)


def sharealike(license):
    """True for CC BY-SA in any version: a poster made from such a photo is an adaptation that has to be
    shared under CC BY-SA too (BY-SA 2.0 to 4.0 all allow a later version, so 4.0 fits every one)."""
    return bool(re.match(r'CC BY-SA\b', str(license or ''), re.I))


def credit_line(c, lang='en'):
    word = 'Foto' if lang == 'de' else 'Photo'
    lic = c['license'].upper() if c['license'].upper().startswith('CC') else c['license'].title()
    return f"{word}: {c['author']}, {lic}, Wikimedia Commons"


def download(c, out, name, width=3840, lang='en'):
    """Save candidate c as out/<name>.jpg plus <name>.json with the credit; None if Commons refuses.
    Commons serves thumbnails in fixed steps; 3840 px is enough for a sharp 9:16 story crop even
    from a landscape photo. Originals up to that width come as they are."""
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); b = None
    steps = ([None] if c['width'] <= width else [width]) + [w for w in (1920,) if w < c['width']] + [None]
    for w in dict.fromkeys(steps):
        b = fetch(thumb(c['url'], w) if w else c['url'], tries=3)
        if b and b[:2] in (b'\xff\xd8', b'\x89P'): break
        b = None
    if not b: return None
    photo = out / f'{name}.jpg'; photo.write_bytes(b)
    c['credit'] = credit_line(c, lang)
    photo.with_suffix('.json').write_text(json.dumps(c, ensure_ascii=False, indent=1))
    return photo


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search'); s.add_argument('query'); s.add_argument('--out', default='.')
    s.add_argument('--all', action='store_true', help='keep the search order instead of ranking Quality images first')
    s.add_argument('--no-sheet', action='store_true', help='skip the contact sheet (no Pillow needed)')
    g = sub.add_parser('get', help='download a candidate (candidates.json + index) or one Commons file (link or File: title)')
    g.add_argument('candidates', help='candidates.json from search, or a Commons file link / File: title')
    g.add_argument('index', type=int, nargs='?', default=0); g.add_argument('--out', default='.')
    g.add_argument('--width', type=int, default=3840); g.add_argument('--name', default='photo', help='file name without extension, e.g. the category'); g.add_argument('--lang', choices=['de', 'en'], default='en')
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.cmd == 'search':
        try:
            cands = search(a.query, quality=not a.all)
        except RuntimeError as e:
            sys.exit(f'{e}. Nothing is wrong with the query: wait a minute and run the same command again.')
        (out / 'candidates.json').write_text(json.dumps(cands, ensure_ascii=False, indent=1))
        for i, c in enumerate(cands): print(f"{i:2}  {c['license']:14} {c['width']}x{c['height']}  {c['title'][:70]}")
        if cands and not a.no_sheet:
            sheet(cands, out / 'sheet.jpg'); print(out / 'sheet.jpg')
        if not cands: sys.exit('nothing found; try a simpler English query, or ask the user for their own photo')
    else:
        src = pathlib.Path(a.candidates)
        c = json.loads(src.read_text())[a.index] if src.suffix == '.json' and src.exists() else lookup(a.candidates)
        photo = download(c, out, a.name, a.width, a.lang)
        if not photo: sys.exit('download failed: Commons is probably rate-limiting. Wait a minute, then run the same command again (one request at a time, not in parallel).')
        print(photo); print(c['credit']); print(c['page'])


if __name__ == '__main__':
    main()
