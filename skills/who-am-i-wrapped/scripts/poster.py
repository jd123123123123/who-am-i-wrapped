#!/usr/bin/env python3
"""Render a "Who am I, according to ChatGPT?" poster: one photo full-bleed, text on top.

Pure Python + Pillow (numpy optional, for automatic cropping). No browser, no network,
so it runs in Claude, ChatGPT and Codex sandboxes as well as on a laptop. It mirrors
the "Foto" style of poster.html.

Usage:
  python poster.py --answers answers.json --category animal --photo wolf.jpg \
      --credit "Photo: Jane Doe, CC BY-SA 4.0, Wikimedia Commons" --out out/

Writes Instagram-ready JPEGs (1080 px wide, sRGB): who-am-i-animal-feed.jpg (4:5) and
who-am-i-animal-story.jpg (9:16). --format tall adds 3:4 (1080x1440, fills the profile grid);
--png also writes a 2160 px PNG.

answers.json (German keys are accepted too):
  {"answers": {"film": "Interstellar", "animal": "Wolf", ...},
   "reasons": {"animal": "You are independent ..."},
   "handle": "@yourname", "year": 2026, "lang": "en"}
"""
import argparse, datetime, io, json, pathlib, random, sys, zlib
from PIL import Image, ImageCms, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE.parent / 'assets' / 'fonts'
sys.path.insert(0, str(HERE))
import answers as A  # noqa: E402

# Canonical keys and their German aliases (the web tool and the prompt use German keys).
KEYS = ['film', 'animal', 'weather', 'colour', 'scent', 'city', 'song', 'season', 'drink', 'word']
ALIAS = {'tier': 'animal', 'wetter': 'weather', 'farbe': 'colour', 'color': 'colour', 'duft': 'scent',
         'stadt': 'city', 'jahreszeit': 'season', 'getraenk': 'drink', 'getränk': 'drink', 'wort': 'word'}
LABELS = {
    'de': {'film': ('MEIN FILM', 'FILM'), 'animal': ('MEIN TIER', 'TIER'), 'weather': ('MEIN WETTER', 'WETTER'),
           'colour': ('MEINE FARBE', 'FARBE'), 'scent': ('MEIN DUFT', 'DUFT'), 'city': ('MEINE STADT', 'STADT'),
           'song': ('MEIN SONG', 'SONG'), 'season': ('MEINE JAHRESZEIT', 'JAHRESZEIT'),
           'drink': ('MEIN GETRÄNK', 'GETRÄNK'), 'word': ('MEIN WORT FÜR {year}', 'WORT {year}'),
           'suffix': 'LAUT {ki}', 'footer': 'frag {ki}: wer bin ich?', 'cover_sub': 'Zehn Fragen an {ki}. Die Antworten kommen aus meinen Chats.',
           'summary': 'WORAN {ki} DAS FESTMACHT', 'type': 'TYP', 'example': 'FIKTIVES BEISPIEL'},
    'en': {'film': ('MY FILM', 'FILM'), 'animal': ('MY ANIMAL', 'ANIMAL'), 'weather': ('MY WEATHER', 'WEATHER'),
           'colour': ('MY COLOUR', 'COLOUR'), 'scent': ('MY SCENT', 'SCENT'), 'city': ('MY CITY', 'CITY'),
           'song': ('MY SONG', 'SONG'), 'season': ('MY SEASON', 'SEASON'), 'drink': ('MY DRINK', 'DRINK'),
           'word': ('MY WORD FOR {year}', 'WORD {year}'), 'suffix': 'ACCORDING TO {ki}',
           'footer': 'ask {ki}: who am I?', 'cover_sub': 'Ten questions to {ki}, answered from my chats.',
           'summary': 'HOW {ki} GOT THERE', 'type': 'TYPE', 'example': 'FICTIONAL EXAMPLE'},
}
QUOTE_MARKS = {'de': ('„', '“'), 'en': ('“', '”')}
# Title type per category: font file, tracking (em), uppercase.
TITLE = {
    'film': ('Archivo-ExpandedSemiBold', 0.18, True), 'animal': ('Anton-Regular', 0.06, True),
    'weather': ('Archivo-CondensedBlack', 0.0, True), 'colour': ('Archivo-ExpandedBlack', 0.02, True),
    'scent': ('Archivo-WideLight', 0.05, False), 'city': ('Archivo-WideLight', 0.22, True),
    'song': ('Archivo-ExpandedSemiBold', 0.08, True), 'season': ('InstrumentSerif-Italic', 0.0, False),
    'drink': ('BricolageGrotesque-CondensedExtraBold', 0.0, True), 'word': ('BricolageGrotesque-CondensedExtraBold', 0.0, False),
}
# Instagram sizes (px at 1080 width) and the bands its UI covers. Story: profile row on top,
# reply field at the bottom; same values as the web tool (src/engine.js).
FORMATS = {'feed': (1080, 1350), 'tall': (1080, 1440), 'story': (1080, 1920)}
SAFE = {'feed': (76, 52), 'tall': (80, 56), 'story': (330, 340)}
INK = (244, 239, 230)
# Readability floor: the brightest 10 % of photo pixels behind any text may reach at most this
# luma (0-1). Ink is ~0.94, so 0.42 keeps a contrast of about 4:1 even on snow or sky.
TEXT_MAX_LUMA, LABEL_MAX_LUMA = 0.42, 0.5
SRGB = ImageCms.createProfile('sRGB')


def font(name, px):
    return ImageFont.truetype(str(FONTS / f'{name}.ttf'), max(6, int(round(px))))


def width(text, f, tracking=0.0):
    return f.getlength(text) + max(0, len(text) - 1) * tracking * f.size


def draw_text(d, text, x, y, f, fill, tracking=0.0, anchor='l'):
    """Draw text on its baseline at y. anchor l/c/r is horizontal. Returns the width."""
    w = width(text, f, tracking)
    if anchor == 'c': x -= w / 2
    elif anchor == 'r': x -= w
    if not tracking:
        d.text((x, y), text, font=f, fill=fill, anchor='ls'); return w
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor='ls'); x += f.getlength(ch) + tracking * f.size
    return w


def fit(text, name, max_w, max_px, min_px=10, tracking=0.0):
    px = max_px
    while px > min_px and width(text, font(name, px), tracking) > max_w: px -= 1
    return font(name, px)


def wrap(text, f, max_w):
    lines, cur = [], ''
    for word in text.split():
        t = f'{cur} {word}'.strip()
        if cur and f.getlength(t) > max_w: lines.append(cur); cur = word
        else: cur = t
    return balance(lines + ([cur] if cur else []), f, max_w)


def balance(lines, f, max_w):
    """Same number of lines, but broken so they are about equally long: no single word left on the
    last line, the block reads as one shape (centred text set by hand would do the same)."""
    n = len(lines)
    if n < 2 or n > 4: return lines
    words = ' '.join(lines).split()
    if len(words) > 40: return lines
    best = None
    def go(start, left, acc):
        nonlocal best
        if left == 1:
            line = ' '.join(words[start:]); w = f.getlength(line)
            if w <= max_w:
                ws = [f.getlength(x) for x in acc] + [w]
                score = max(ws) - min(ws)
                if best is None or score < best[0]: best = (score, acc + [line])
            return
        for end in range(start + 1, len(words) - left + 2):
            line = ' '.join(words[start:end])
            if f.getlength(line) > max_w: break
            go(end, left - 1, acc + [line])
    go(0, n, [])
    return best[1] if best else lines


def load_photo(path):
    """Open a photo upright and in sRGB (phone and camera photos often carry Display P3 or Adobe RGB)."""
    img = ImageOps.exif_transpose(Image.open(path))
    icc = img.info.get('icc_profile')
    if icc:
        try:
            img = ImageCms.profileToProfile(img.convert('RGB'), ImageCms.ImageCmsProfile(io.BytesIO(icc)), SRGB, outputMode='RGB')
        except Exception:
            pass
    return trim_frame(img.convert('RGB'))


def trim_frame(img, max_share=0.08):
    """Cut off a scanned or added frame: plain stripes along an edge (each row or column almost one
    colour, little like the picture next to it), up to 8 % per side. Photos without a frame stay as
    they are."""
    W, H = img.size
    small = img.resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR)
    w, h = small.size
    px = small.load()
    def stats(coords):
        vals = [px[x, y] for x, y in coords]
        n = len(vals)
        mean = [sum(v[i] for v in vals) / n for i in range(3)]
        return mean, max(sum((v[i] - mean[i]) ** 2 for v in vals) / n for i in range(3)) ** 0.5
    def depth(line_at, length):
        # Count near-uniform lines from the edge; it is a frame only if it ends in a hard step into
        # the picture. A clear sky or a night sky also starts flat, but fades in softly.
        lim = int(length * max_share); k = 0; last = None
        while k < lim:
            mean, sd = stats(line_at(k))
            if sd >= 10: break
            last = mean; k += 1
        if not k or k >= lim: return 0
        inner, _ = stats(line_at(k + 1)) if k + 1 < length else (last, 0)
        step = max(abs(last[i] - inner[i]) for i in range(3))
        return k if step > 28 else 0
    # only the middle 80 % of each line, so a frame on the other edges does not count as detail
    xs, ys = range(w // 10, w - w // 10), range(h // 10, h - h // 10)
    top = depth(lambda k: [(x, k) for x in xs], h)
    bot = depth(lambda k: [(x, h - 1 - k) for x in xs], h)
    lef = depth(lambda k: [(k, y) for y in ys], w)
    rig = depth(lambda k: [(w - 1 - k, y) for y in ys], w)
    if not (top or bot or lef or rig): return img
    pad = 2  # a little extra, so no seam of the frame stays
    box = (min(W, (lef + pad) * 4) if lef else 0, min(H, (top + pad) * 4) if top else 0,
           W - ((rig + pad) * 4 if rig else 0), H - ((bot + pad) * 4 if bot else 0))
    if box[2] - box[0] < W * 0.7 or box[3] - box[1] < H * 0.7: return img
    return img.crop(box)


def saliency(img):
    """Where the eye goes: spectral-residual saliency plus colour contrast, on a small copy.
    Returns a 2-D numpy array, or None without numpy."""
    try:
        import numpy as np
    except ImportError:
        return None
    sw = 128; sh = max(8, round(sw * img.height / img.width))
    small = img.resize((sw, sh), Image.BILINEAR)
    g = np.asarray(small.convert('L'), dtype=float)
    F = np.fft.fft2(g); amp = np.log(np.abs(F) + 1e-6); ph = np.angle(F)
    avg = sum(np.roll(np.roll(amp, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    sr = np.abs(np.fft.ifft2(np.exp(amp - avg + 1j * ph))) ** 2
    lab = np.asarray(small.convert('LAB'), dtype=float)
    col = np.sqrt(((lab - lab.reshape(-1, 3).mean(0)) ** 2).sum(-1))
    def norm(a):
        a = np.asarray(Image.fromarray((255 * (a - a.min()) / (np.ptp(a) + 1e-9)).astype('uint8')).filter(ImageFilter.GaussianBlur(3)), float)
        return a / (a.max() + 1e-9)
    sal = norm(sr) + 0.5 * norm(col)
    # The FFT wraps around, which lights up the borders; fade them out and add a mild centre prior,
    # as photographers rarely put the subject at the very edge.
    yy, xx = np.mgrid[0:sh, 0:sw]
    edge = np.clip(np.minimum.reduce([xx, sw - 1 - xx, yy, sh - 1 - yy]) / (0.08 * min(sw, sh)), 0, 1)
    prior = np.exp(-((xx / sw - 0.5) / 0.45) ** 2 - ((yy / sh - 0.45) / 0.55) ** 2)
    return sal * edge * (0.4 + 0.6 * prior)


def crop_box(img, w, h, focus):
    """Crop window (in source pixels) with the target aspect. focus='auto' places the most
    salient area horizontally centred and vertically in the upper part, above the text."""
    s = max(w / img.width, h / img.height)
    cw, ch = min(w / s, img.width), min(h / s, img.height)  # float rounding must not exceed the photo
    fx, fy = (0.5, 0.5) if focus == 'auto' else focus
    x = (img.width - cw) * 0.5; y = (img.height - ch) * 0.5
    if focus != 'auto':
        x = img.width * fx - cw / 2; y = img.height * fy - ch / 2
    else:
        sal = saliency(img)
        if sal is not None:
            import numpy as np
            sh, sw = sal.shape; k = sw / img.width
            if cw < img.width - 1:  # free horizontal axis: centre the subject
                win = cw * k; best, bx = -1, 0
                for x0 in np.linspace(0, sw - win, 41):
                    xs = np.arange(sw); wgt = np.exp(-((xs - (x0 + win / 2)) / (win * 0.32)) ** 2)
                    wgt[(xs < x0) | (xs > x0 + win)] = 0
                    v = (sal.sum(0) * wgt).sum()
                    if v > best: best, bx = v, x0
                x = bx / k
            if ch < img.height - 1:  # free vertical axis: subject at ~38 % from the top
                win = ch * k; best, by = -1, 0
                for y0 in np.linspace(0, sh - win, 41):
                    ys = np.arange(sh); wgt = np.exp(-((ys - (y0 + win * 0.38)) / (win * 0.3)) ** 2)
                    wgt[(ys < y0) | (ys > y0 + win)] = 0
                    v = (sal.sum(1) * wgt).sum()
                    if v > best: best, by = v, y0
                y = by / k
    x = max(0, min(img.width - cw, x)); y = max(0, min(img.height - ch, y))
    return (x, y, x + cw, y + ch), s


def shade(w, h):
    """Dark at the top for the label, clear in the middle, strong at the bottom for the text block."""
    stops = [(0, 0.38), (0.2, 0), (0.48, 0), (0.76, 0.6), (1, 0.84)]
    col = Image.new('L', (1, h))
    for yy in range(h):
        t = yy / (h - 1)
        for (a, va), (b, vb) in zip(stops, stops[1:]):
            if a <= t <= b:
                k = (t - a) / (b - a); k = k * k * (3 - 2 * k)  # eased, so no visible edge where the shade starts
                col.putpixel((0, yy), round(255 * (va + (vb - va) * k))); break
    return col.resize((w, h))


def luma_behind(canvas, mask, y0, y1):
    """90th percentile luma (0-1) of the photo behind the text pixels in rows y0..y1."""
    y0, y1 = max(0, int(y0)), min(canvas.height, int(y1))
    if y1 <= y0: return 0.0
    m = mask.crop((0, y0, canvas.width, y1)).filter(ImageFilter.MaxFilter(9)).point(lambda a: 255 if a > 40 else 0)
    hist = canvas.crop((0, y0, canvas.width, y1)).convert('L').histogram(mask=m)
    n = sum(hist)
    if not n: return 0.0
    acc = 0
    for v in range(255, -1, -1):
        acc += hist[v]
        if acc >= n * 0.1: return v / 255
    return 0.0


BUSY_MAX = 9.0


def busyness(canvas, y0, y1):
    """Mean local contrast (0-255) of the photo in rows y0..y1, at 540 px width: how much fine detail
    sits behind the text."""
    band = canvas.crop((0, y0, canvas.width, y1)).convert('L')
    k = 540 / band.width
    band = band.resize((540, max(1, int(band.height * k))), Image.BILINEAR)
    edges = band.filter(ImageFilter.FIND_EDGES)
    hist = edges.histogram(); n = sum(hist)
    return sum(i * c for i, c in enumerate(hist)) / n if n else 0.0


def darken_band(canvas, y0, y1, factor, feather):
    """Multiply rows y0..y1 by factor, with soft edges, so the scrim stays invisible as a shape."""
    W, H = canvas.size
    m = Image.new('L', (1, H), 0)
    for yy in range(H):
        if y0 <= yy <= y1: a = 1.0
        elif yy < y0: a = max(0.0, 1 - (y0 - yy) / feather)
        else: a = max(0.0, 1 - (yy - y1) / feather)
        m.putpixel((0, yy), round(255 * a * (1 - factor)))
    return Image.composite(Image.new('RGB', (W, H), 0), canvas, m.resize((W, H)))


def grain(w, h, seed):
    """Fine, seeded film grain, so flat areas do not band after Instagram's compression and the
    same input always gives the same file."""
    gw, gh = w // 2, h // 2
    rnd = random.Random(seed)
    n = Image.frombytes('L', (gw, gh), rnd.randbytes(gw * gh)).filter(ImageFilter.GaussianBlur(0.6))
    return n.resize((w, h)).convert('RGB')


def parsed(data):
    """Die Eingabe in fester Form (answers.parse), egal ob flach, verschachtelt, deutsch oder englisch."""
    if isinstance(data, dict) and data.get('_parsed'): return data
    p = A.parse(data)
    p['_parsed'] = True
    return p


def normalise(data):
    """(answers, reasons) mit kanonischen Schlüsseln; bleibt für ältere Aufrufer erhalten."""
    p = parsed(data)
    return dict(p['answers']), dict(p['reasons'])


def texts_for(p, category, fmt, quotes=True):
    """Welche Texte ein Poster zeigt. Feed bleibt ruhig (Grund + kurzes Zitat), die Story hat Platz für die
    Erklärung und das Zitat. quotes=False lässt jedes Zitat weg."""
    story = fmt == 'story'
    moment = A.shorten(p['moments'].get(category, '')) if quotes and p.get('quotes', True) else ''
    return {'reason': p['reasons'].get(category, ''),
            'explanation': p['explanations'].get(category, '') if story else '',
            'moment': moment}


def ki_upper(p):
    return A.ki_name(p).upper()


def render(data, category, photo, credit, fmt, scale=2, focus='auto', lang=None, report=None, cover=False, quotes=True, detail=True):
    """Return the poster as an RGB image at scale x 1080 px wide. If report is a dict, it gets
    the crop, the photo's upscale factor and the contrast fixes, for checking a series.
    cover=True makes the carousel cover: the question as title, all ten answers as the cast.
    quotes=False leaves out every quote ("Zitate weglassen")."""
    p = parsed(data)
    answers = p['answers']
    category = ALIAS.get(category, category)
    if not cover:
        if category not in KEYS: sys.exit(f'unknown category {category!r}, use one of {KEYS}')
        if category not in answers: sys.exit(f'answers.json has no answer for {category!r}')
    lang = lang or p['lang']
    ki = A.ki_name(p)
    L, year = LABELS[lang], p['year'] or datetime.date.today().year
    W0, H0 = FORMATS[fmt]; W, H, u = W0 * scale, H0 * scale, scale
    story = fmt == 'story'
    rep = report if report is not None else {}
    canvas = base_canvas(photo, W, H, W0, focus, rep)
    # One column for everything: 90 px margins keep text inside the 3:4 profile-grid crop
    # (Instagram cuts ~34 px off each side of a 4:5 post there).
    mx = 90 * u; inner = W - 2 * mx
    top, bottom = SAFE[fmt][0] * u, H - SAFE[fmt][1] * u

    text = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(text)
    # Label on top: what the poster answers
    suffix = L['suffix'].format(ki=ki.upper())
    lab = suffix if cover else L[category][0].format(year=year) + ' ' + suffix
    lf0 = fit(lab, 'Archivo-CondensedSemiBold', inner, (28 if story else 26) * u, 16 * u, 0.3)
    draw_text(d, lab, W / 2, top, lf0, INK + (235,), 0.3, 'c')
    label_band = (top - lf0.size * 1.1, top + lf0.size * 0.3)
    if p.get('example'):  # example data is fictional and says so on the image
        xf = font('Archivo-CondensedSemiBold', 20 * u)
        draw_text(d, L['example'], W / 2, top + lf0.size * 1.25, xf, INK + (200,), 0.2, 'c')
    # Footer, in the poster's own condensed face
    fpx = (21 if story else 19) * u
    ff = font('Archivo-CondensedSemiBold', fpx)
    draw_text(d, L['footer'].format(ki=ki).upper(), mx, bottom, ff, INK + (170,), 0.16)
    if p.get('handle'): draw_text(d, p['handle'].upper(), W - mx, bottom, ff, INK + (235,), 0.16, 'r')
    # The cast: all ten answers in the same order on every poster, the current one in full white,
    # so the block has the same shape across the series and shows where you are in it.
    y = cast(d, answers, None if cover else category, L, year, W, inner, bottom - fpx * 3.0, u, story, all_on=cover)
    # a hairline between the credits and the words above: the quiet detail printed posters have
    hl = 64 * u; hy = y - (27 if story else 25) * u * 1.75
    d.line([(W / 2 - hl / 2, hy), (W / 2 + hl / 2, hy)], fill=INK + (120,), width=max(1, u))
    y = hy - (27 if story else 25) * u * 1.6
    t = {'reason': '', 'explanation': '', 'moment': ''} if cover else texts_for(p, category, fmt, quotes)
    if not detail: t['explanation'] = t['moment'] = ''
    if cover:
        t['reason'] = L['cover_sub'].format(ki=ki)
    rep['texts'] = {k: v for k, v in t.items() if v}
    # Quote, set as a quote: a large opening mark above, the words in italics, no extra quotation marks
    if t['moment']:
        if story:
            qf, ql = wrap_fit(t['moment'], 'InstrumentSerif-Italic', inner * 0.86, 36 * u, 30 * u, 3)
            qpx = qf.size
            for i, line in enumerate(reversed(ql)): draw_text(d, line, W / 2, y - i * qpx * 1.22, qf, INK + (235,), 0, 'c')
            first = y - (len(ql) - 1) * qpx * 1.22          # baseline of the first quote line
            mark = font('InstrumentSerif-Italic', 110 * u)
            glyph = '“'                                       # the high mark, also in German: a decorative sign, not punctuation
            gb = mark.getbbox(glyph, anchor='ls')             # ink box relative to the baseline
            base = first - qpx * 0.82 - 10 * u - gb[3]        # ink bottom sits 10 px above the first line's cap height
            draw_text(d, glyph, W / 2, base, mark, INK + (150,), 0, 'c')
            y = base + gb[1] - 14 * u
        else:  # feed: one or two calm lines, with plain quotation marks
            q = quoted(t['moment'], lang)
            qf, ql = wrap_fit(q, 'InstrumentSerif-Italic', inner * 0.9, 30 * u, 26 * u, 99)
            qpx = qf.size
            if len(ql) <= 2:
                for i, line in enumerate(reversed(ql)): draw_text(d, line, W / 2, y - i * qpx * 1.2, qf, INK + (215,), 0, 'c')
                y -= qpx * 1.2 * len(ql) + qpx * 0.5
            else:
                rep['moment_skipped'] = 'too long for the feed poster'
    # Explanation (story only): two or three plain sentences, sans serif, up to five lines
    if t['explanation']:
        ef, el = wrap_fit(t['explanation'], 'Inter-Regular', inner * 0.92, 31 * u, 27 * u, 5)
        epx = ef.size
        y -= epx * 0.4
        for i, line in enumerate(reversed(el)): draw_text(d, line, W / 2, y - i * epx * 1.42, ef, INK + (232,), 0, 'c')
        y -= epx * 1.42 * len(el) + epx * 0.5
    # Reason in italics (the AI's own words), up to three lines
    if t['reason']:
        gpx = ((34 if story else 30) if cover else (44 if story else 38)) * u
        gf, lines = wrap_fit(t['reason'], 'InstrumentSerif-Italic', inner * 0.92, gpx, 26 * u, 3)
        gpx = gf.size
        for i, line in enumerate(reversed(lines)): draw_text(d, line, W / 2, y - i * gpx * 1.22, gf, INK + (250,), 0, 'c')
        y -= gpx * 1.22 * len(lines) + gpx * 0.85
    # Title: as large as fits, on its own layer for the soft shadow
    if cover:
        name, tr, upper = 'Anton-Regular', 0.02, True
        title = 'WER BIN ICH?' if lang == 'de' else 'WHO AM I?'
    else:
        name, tr, upper = TITLE[category]
        title = answers[category].upper() if upper else answers[category]
    dense = story and (t['explanation'] or t['moment'])
    max_h = (200 if dense else 260 if story else 220 if cover else 190) * u
    tf = fit(title, name, inner * 0.96, max_h * 0.95, 20 * u, tr)
    tlines = [title]
    if width(title, tf, tr) > inner * 0.96 or (tf.size < max_h * 0.45 and ' ' in title):  # long titles: two lines
        words = title.split(); best = None
        for i in range(1, len(words)):
            a, b = ' '.join(words[:i]), ' '.join(words[i:])
            px = min(fit(a, name, inner * 0.96, max_h * 0.5, 20 * u, tr).size, fit(b, name, inner * 0.96, max_h * 0.5, 20 * u, tr).size)
            if not best or px > best[0]: best = (px, [a, b])
        if best and best[0] > tf.size: tf, tlines = font(name, best[0]), best[1]
    # Lift the title by its descenders (the p in "Spätsommer"), so they never touch the text below.
    y -= max(0, max(tf.getbbox(tlines[-1], anchor='ls')[3], 0)) + 6 * u
    tlayer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tlayer)
    for i, line in enumerate(reversed(tlines)): draw_text(td, line, W / 2, y - i * tf.size, tf, INK + (255,), tr, 'c')
    title_top = y - len(tlines) * tf.size * 0.95
    # Stabil-Modus: the archetype as a small line above the title
    arch = (p.get('archetypen') or {}) if isinstance(p.get('archetypen'), dict) else {}
    arch_name = arch.get(category) or arch.get(A.DE_KEYS.get(category, ''))
    if arch_name and not cover:
        af = font('Archivo-CondensedSemiBold', (24 if story else 22) * u)
        draw_text(d, f"{L['type']}: {arch_name}".upper(), W / 2, title_top - 18 * u, af, INK + (210,), 0.14, 'c')
        title_top -= af.size * 1.4
    rep['title_top'] = round(title_top / u)
    canvas = finish(canvas, text, tlayer, title_top, label_band, H, W, u, rep)
    canvas = draw_credit(canvas, credit, lang, W, H, bottom, story, u)
    seed = zlib.crc32(f'{category}|{answers.get(category, "")}|{fmt}|{cover}'.encode())
    return Image.blend(canvas, grain(W, H, seed), 0.025)


def render_detail(data, category, photo, fmt='story', scale=2, focus='auto', lang=None, quotes=True, report=None):
    """The "why" frame: when explanation and quote would bury the photo on the story poster, they get a story
    of their own, right after it. Blurred photo, the answer, the reason, the explanation and the quote."""
    p = parsed(data); lang = lang or p['lang']; ki = A.ki_name(p)
    category = ALIAS.get(category, category)
    L, year = LABELS[lang], p['year'] or datetime.date.today().year
    W0, H0 = FORMATS[fmt]; W, H, u = W0 * scale, H0 * scale, scale
    rep = report if report is not None else {}
    canvas = blurred(photo, W, H, focus)
    d = ImageDraw.Draw(canvas)
    mx = 90 * u; inner = W - 2 * mx
    top, bottom = SAFE[fmt][0] * u, H - SAFE[fmt][1] * u
    t = texts_for(p, category, 'story', quotes)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    head = ('WARUM ' if lang == 'de' else 'WHY ') + L[category][0].format(year=year) + '?'
    hf = fit(head, 'Archivo-CondensedSemiBold', inner, 30 * u, 18 * u, 0.2)
    draw_text(d, head, W / 2, top, hf, INK + (245,), 0.2, 'c')
    y = 0
    name, tr, upper = TITLE[category]
    title = p['answers'][category].upper() if upper else p['answers'][category]
    tf = fit(title, name, inner * 0.96, 150 * u, 20 * u, tr)
    y += tf.size * 0.9
    draw_text(dl, title, W / 2, y, tf, INK + (255,), tr, 'c')
    y += 40 * u
    blocks = [('reason', 'InstrumentSerif-Italic', 44, 34, 4, 1.2, 255), ('explanation', 'Inter-Regular', 34, 30, 9, 1.42, 235)]
    for key, fname, px, mn, nmax, lh, a in blocks:
        if not t[key]: continue
        f, lines = wrap_fit(t[key], fname, inner * 0.94, px * u, mn * u, nmax)
        y += f.size * 1.1
        for line in lines: draw_text(dl, line, W / 2, y, f, INK + (a,), 0, 'c'); y += f.size * lh
        y += f.size * 0.4
    if t['moment']:
        mark = font('InstrumentSerif-Italic', 110 * u); gb = mark.getbbox('“', anchor='ls')
        y += -gb[1] + 10 * u
        draw_text(dl, '“', W / 2, y, mark, INK + (150,), 0, 'c')
        f, lines = wrap_fit(t['moment'], 'InstrumentSerif-Italic', inner * 0.86, 40 * u, 32 * u, 4)
        y += f.size * 0.8
        for line in lines: draw_text(dl, line, W / 2, y, f, INK + (235,), 0, 'c'); y += f.size * 1.22
    # centre the block between the heading and the footer
    y0 = top + 60 * u + max(0, (bottom - top - 140 * u - y) / 2)
    canvas.paste(layer, (0, int(y0)), layer)
    y += y0
    rep['bottom_of_text'] = round(y / u); rep['overflow'] = y > bottom - 60 * u
    ff = font('Archivo-CondensedSemiBold', 24 * u)
    draw_text(d, L['footer'].format(ki=ki).upper(), mx, bottom, ff, INK + (185,), 0.08)
    if p.get('handle'): draw_text(d, p['handle'].upper(), W - mx, bottom, ff, INK + (255,), 0.08, 'r')
    if p.get('example'): draw_text(d, L['example'], W / 2, top + 32 * u, font('Archivo-CondensedSemiBold', 20 * u), INK + (200,), 0.2, 'c')
    seed = zlib.crc32(f'detail|{category}|{fmt}'.encode())
    return Image.blend(canvas, grain(W, H, seed), 0.025)


def blurred(photo, W, H, focus='auto'):
    """The photo as a dark, soft background for text-only frames; a plain dark field without a photo."""
    if not photo: return Image.new('RGB', (W, H), (16, 16, 19))
    img = load_photo(photo)
    box, _ = crop_box(img, W, H, focus)
    img = img.resize((W // 8, H // 8), Image.LANCZOS, box=box).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
    return Image.blend(img, Image.new('RGB', (W, H), (10, 10, 12)), 0.78)


# A story poster whose text block would start above this share of the height buries its photo; then the
# explanation and the quote move to their own "why" frame (render_detail).
DETAIL_SPLIT = 0.42


def wrap_fit(text, name, max_w, px, min_px, max_lines):
    """Wrap text, shrinking the size down to min_px until it fits in max_lines; whatever still does not
    fit is cut and ends with an ellipsis, so nothing runs into the next block."""
    while True:
        f = font(name, px); lines = wrap(text, f, max_w)
        if len(lines) <= max_lines or px <= min_px: break
        px -= 1
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [ellipsize(' '.join(lines[max_lines - 1:]), f, max_w)]
    return f, lines


# Grade: a soft S-curve (deeper blacks, highlights kept), a little more colour and a quiet vignette, so
# the photo reads rich instead of hazy under the shade. Same for every photo: the series stays one look.
_CURVE = [round(255 * ((1 - 0.32) * x + 0.32 * (x * x * (3 - 2 * x)))) for x in (i / 255 for i in range(256))]


def grade(img):
    img = img.point(_CURVE * 3)
    img = ImageEnhance.Color(img).enhance(1.07)
    W, H = img.size
    v = Image.radial_gradient('L').resize((W, H), Image.BICUBIC).point(lambda a: round(255 * 0.20 * max(0, (a / 255 - 0.55) / 0.45) ** 1.6))
    return Image.composite(Image.new('RGB', (W, H), 0), img, v)


def base_canvas(photo, W, H, W0, focus, rep):
    if photo:
        img = load_photo(photo)
        box, s = crop_box(img, W, H, focus)
        canvas = grade(img.resize((W, H), Image.LANCZOS, box=box))
        rep['upscale'] = round(s * W0 / W, 2)  # > 1 means the photo is enlarged for a 1080 px export
        rep['crop'] = [round(v) for v in box]
    else:  # no photo: a calm dark field, so the poster still works
        canvas = Image.new('RGB', (W, H), (18, 18, 22))
        rep['upscale'] = 0
    return Image.composite(Image.new('RGB', (W, H), 0), canvas, shade(W, H))


def cast(d, answers, current, L, year, W, inner, y_last, u, story, all_on=False):
    """Draw the ten answers as film credits, last row on y_last; returns the y of the first row."""
    keys = [k for k in KEYS if k in answers]
    def item_w(k, px):
        lf, vf = font('Archivo-CondensedSemiBold', px * 0.58), font('Archivo-CondensedRegular', px)
        return width(L[k][1].format(year=year), lf, 0.12) + px * 0.3 + width(answers[k].upper(), vf, 0.04)
    def row_w(row, px): return sum(item_w(k, px) for k in row) + px * 0.95 * (len(row) - 1)
    min_bpx = 21 * u
    for split in ((4, 3, 3), (4, 4, 2), (3, 3, 2, 2), (2, 2, 2, 2, 2)):
        rows, i = [], 0
        for n in split: rows.append(keys[i:i + n]); i += n
        rows = [r for r in rows if r]
        if sum(map(len, rows)) < len(keys): rows.append(keys[i:])
        bpx = (27 if story else 25) * u
        while bpx > min_bpx and max(row_w(r, bpx) for r in rows) > inner: bpx -= 1
        if max(row_w(r, bpx) for r in rows) <= inner: break
    lf, vf = font('Archivo-CondensedSemiBold', bpx * 0.58), font('Archivo-CondensedRegular', bpx)
    lh = bpx * 1.5
    y = y_last - lh * (len(rows) - 1)
    for i, row in enumerate(rows):
        x, by = W / 2 - row_w(row, bpx) / 2, y + i * lh
        for j, k in enumerate(row):
            if j: x += bpx * 0.95
            on = all_on or k == current
            x += draw_text(d, L[k][1].format(year=year), x, by - bpx * 0.03, lf, INK + (190 if on else 120,), 0.12) + bpx * 0.3
            x += draw_text(d, answers[k].upper(), x, by, vf, INK + (255 if on else 150,), 0.04)
    return y


def finish(canvas, text, tlayer, title_top, label_band, H, W, u, rep):
    # Readability: measure the photo behind the text and darken that band until the floor holds.
    alpha = Image.composite(tlayer, text, tlayer).split()[3]
    fixes = {}
    for zone, (y0, y1), limit in (('text', (title_top - 20 * u, H), TEXT_MAX_LUMA), ('label', label_band, LABEL_MAX_LUMA)):
        before = luma_behind(canvas, alpha, y0, y1)
        for _ in range(3):
            lum = luma_behind(canvas, alpha, y0, y1)
            if lum <= limit: break
            canvas = darken_band(canvas, y0 - 10 * u, y1, max(0.35, limit / lum * 0.97), 220 * u)
        fixes[zone] = (round(before, 2), round(luma_behind(canvas, alpha, y0, y1), 2))
    rep['luma_behind_text'] = fixes
    # Busy ground (roofs, leaves, crowds): bright enough to pass the floor, but the letters still fight
    # the detail. Measure the fine detail behind the text block and settle it with a deeper, soft band.
    y0 = int(max(0, title_top - 20 * u))
    busy = busyness(canvas, y0, H)
    rep['busy_behind_text'] = round(busy, 1)
    if busy > BUSY_MAX:
        canvas = darken_band(canvas, y0 - 30 * u, H, max(0.7, BUSY_MAX / busy), 260 * u)
    shadow = alpha.filter(ImageFilter.GaussianBlur(14 * u)).point(lambda a: a * 0.35)
    canvas.paste((0, 0, 0), (0, 0), shadow)
    glow = tlayer.split()[3].filter(ImageFilter.GaussianBlur(20 * u)).point(lambda a: a * 0.45)
    canvas.paste((0, 0, 0), (0, 0), glow)
    canvas.paste(text, (0, 0), text); canvas.paste(tlayer, (0, 0), tlayer)
    return canvas


def draw_credit(canvas, credit, lang, W, H, bottom, story, u):
    if credit and lang == 'de' and credit.startswith('Photo:'): credit = 'Foto:' + credit[6:]
    elif credit and lang == 'en' and credit.startswith('Foto:'): credit = 'Photo:' + credit[5:]
    # Photo credit, vertical at the right edge, reading upwards from the footer line, where the
    # photo is darkest. 52 px in, so the profile grid's 3:4 crop does not cut it.
    if credit:
        cf = fit(credit, 'Archivo-CondensedRegular', H * 0.45, (18 if story else 17) * u, 13 * u)
        strip = Image.new('RGBA', (int(width(credit, cf, 0.03)) + 4, int(cf.size * 1.4)), (0, 0, 0, 0))
        draw_text(ImageDraw.Draw(strip), credit, 0, cf.size * 1.05, cf, INK + (190,), 0.03)
        strip = strip.rotate(90, expand=True)
        sh = strip.split()[3].filter(ImageFilter.GaussianBlur(6 * u)).point(lambda a: a * 0.5)
        pos = (W - 52 * u - strip.width // 2, int(bottom - strip.height))
        canvas.paste((0, 0, 0), pos, sh); canvas.paste(strip, pos, strip)
    return canvas


def render_summary(data, fmt='feed', scale=2, lang=None, quotes=True, photo=None, report=None):
    """Closing slide "Woran <KI> das festmacht": every answer with the quote it rests on (or the reason,
    when quotes are off or missing). Dark, calm, readable at phone size (no text under 26 px at 1080)."""
    p = parsed(data); lang = lang or p['lang']; ki = A.ki_name(p)
    L, year = LABELS[lang], p['year'] or datetime.date.today().year
    W0, H0 = FORMATS[fmt]; W, H, u = W0 * scale, H0 * scale, scale
    rep = report if report is not None else {}
    canvas = blurred(photo, W, H)
    d = ImageDraw.Draw(canvas)
    mx = 90 * u; inner = W - 2 * mx
    top, bottom = SAFE[fmt][0] * u, H - SAFE[fmt][1] * u
    head = L['summary'].format(ki=ki.upper())
    hf = fit(head, 'Archivo-CondensedSemiBold', inner, 30 * u, 18 * u, 0.2)
    draw_text(d, head, W / 2, top, hf, INK + (245,), 0.2, 'c')
    if p.get('example'):
        draw_text(d, L['example'], W / 2, top + 32 * u, font('Archivo-CondensedSemiBold', 20 * u), INK + (200,), 0.2, 'c')
    keys = [k for k in KEYS if k in p['answers']]
    y0, y1 = top + 56 * u, bottom - 50 * u
    row_h = (y1 - y0) / max(1, len(keys))
    lf = font('Archivo-CondensedSemiBold', 22 * u); af = font('Archivo-CondensedRegular', 34 * u)
    used = []
    for i, k in enumerate(keys):
        y = y0 + i * row_h
        lw = draw_text(d, L[k][1].format(year=year), mx, y + 34 * u, lf, INK + (170,), 0.08)
        draw_text(d, p['answers'][k].upper(), mx + lw + 14 * u, y + 34 * u, af, INK + (255,), 0.01)
        moment = A.shorten(p['moments'].get(k, '')) if quotes and p.get('quotes', True) else ''
        body = quoted(moment, lang) if moment else p['reasons'].get(k, '')
        used.append('moment' if moment else 'reason' if body else '')
        if body:
            gf, gl = wrap_fit(body, 'InstrumentSerif-Italic', inner, 28 * u, 26 * u, 2)
            gpx = gf.size
            for j, line in enumerate(gl): draw_text(d, line, mx, y + 34 * u + (j + 1) * gpx * 1.15, gf, INK + (220,), 0, 'l')
    ff = font('Archivo-CondensedSemiBold', 22 * u)
    draw_text(d, L['footer'].format(ki=ki).upper(), mx, bottom, ff, INK + (185,), 0.08)
    if p.get('handle'): draw_text(d, p['handle'].upper(), W - mx, bottom, ff, INK + (255,), 0.08, 'r')
    rep['rows'] = used
    seed = zlib.crc32(f'summary|{fmt}|{quotes}'.encode())
    return Image.blend(canvas, grain(W, H, seed), 0.025)


def quoted(text, lang):
    """Put quotation marks around a quote, unless it already carries its own („…“, “…”, "…")."""
    if any(c in text for c in '„“”"‚«»'): return text
    return QUOTE_MARKS[lang][0] + text + QUOTE_MARKS[lang][1]


def ellipsize(text, f, max_w):
    if f.getlength(text) <= max_w: return text
    while text and f.getlength(text + ' …') > max_w: text = text[:-1]
    return text.rstrip(' ,;:.') + ' …'


def save_instagram(img, path, width=1080):
    """Instagram shows 1080 px; give it exactly that, as a high-quality sRGB JPEG with full
    colour resolution (no chroma subsampling, so red and blue text stays crisp)."""
    if img.width != width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
        img = img.filter(ImageFilter.UnsharpMask(radius=0.9, percent=45, threshold=2))  # crisp type and fur after downscaling
    icc = ImageCms.ImageCmsProfile(SRGB).tobytes()
    img.save(path, 'JPEG', quality=95, subsampling=0, optimize=True, icc_profile=icc)


def preview_crops(photo, fmt, path):
    """Contact sheet of crop positions for one format, labelled with the --focus value to pass."""
    from PIL import ImageDraw as D
    img = load_photo(photo); W, H = FORMATS[fmt]
    box, _ = crop_box(img, W, H, 'auto')
    cands = [('auto', box)]
    for f in (0.2, 0.35, 0.5, 0.65, 0.8):
        b, _ = crop_box(img, W, H, (f, 0.5) if img.width / img.height > W / H else (0.5, f))
        cands.append((f'{f},0.5' if img.width / img.height > W / H else f'0.5,{f}', b))
    tw = 240; th = round(tw * H / W)
    sheet = Image.new('RGB', (len(cands) * (tw + 10) + 10, th + 50), 'white'); d = D.Draw(sheet)
    for i, (lab, b) in enumerate(cands):
        t = img.resize((tw, th), Image.LANCZOS, box=b)
        # the lower 40 % will be dark and carry the text: show it
        t = Image.composite(Image.new('RGB', (tw, th), 0), t, shade(tw, th))
        sheet.paste(t, (10 + i * (tw + 10), 10)); d.text((10 + i * (tw + 10), th + 20), f'--focus {lab}', fill='black')
    sheet.save(path, quality=85)
    return path


def parse_focus(v):
    return 'auto' if v in (None, '', 'auto') else tuple(float(x) for x in str(v).split(','))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--answers', required=True, help='JSON file with answers (and optional reasons, handle, year, lang)')
    ap.add_argument('--category', required=True, help=f'one of {KEYS} (German keys work too)')
    ap.add_argument('--photo', help='background photo; omit for a plain dark poster')
    ap.add_argument('--credit', default='', help='photo credit, e.g. "Photo: Jane Doe, CC BY-SA 4.0, Wikimedia Commons"')
    ap.add_argument('--format', default='both', choices=['feed', 'tall', 'story', 'both', 'all'],
                    help='both = feed + story (default); all = feed + tall + story')
    ap.add_argument('--focus', default='auto', help='auto (default) or x,y between 0 and 1, e.g. 0.3,0.5 keeps the left side')
    ap.add_argument('--lang', choices=['de', 'en'])
    ap.add_argument('--png', action='store_true', help='also write a 2160 px PNG')
    ap.add_argument('--out', default='.', help='output folder')
    ap.add_argument('--preview-crops', action='store_true', help='only write crops-<format>.jpg: crop options to pick from by eye')
    a = ap.parse_args(argv)
    data = json.loads(pathlib.Path(a.answers).read_text(encoding='utf-8'))
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cat = ALIAS.get(a.category.lower(), a.category.lower())
    fmts = {'both': ['feed', 'story'], 'all': ['feed', 'tall', 'story']}.get(a.format, [a.format])
    if a.preview_crops:
        if not a.photo: sys.exit('--preview-crops needs --photo')
        for fmt in fmts: print(preview_crops(a.photo, fmt, out / f'crops-{fmt}.jpg'))
        return
    for fmt in fmts:
        rep = {}
        img = render(data, cat, a.photo, a.credit, fmt, 2, parse_focus(a.focus), a.lang, rep)
        p = out / f'who-am-i-{cat}-{fmt}.jpg'; save_instagram(img, p); print(p)
        if a.png:
            q = p.with_suffix('.png'); img.save(q, optimize=True); print(q)
        if rep.get('upscale', 0) > 1.25:
            print(f'warning: the photo is enlarged {rep["upscale"]}x for {fmt} and will look soft; use a larger or portrait photo', file=sys.stderr)


if __name__ == '__main__':
    main()
