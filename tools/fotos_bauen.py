#!/usr/bin/env python3
"""Fotos für web/: je Archetyp (Stabil-Modus) ein von Hand ausgesuchtes, frei lizenziertes Commons-Foto.

Eingabe: tools/fotos/auswahl-*.json, von Hand nach Blick auf die Kontaktbögen von find_photo.py geschrieben:
  {"<kategorie>": {"<archetyp-id>": {"datei": "Commons-Dateiname", "fokus": "0.5,0.4", "warum": "kurz"}},
   "standard": {"<kategorie>": "<archetyp-id>"}}          # Foto für den freien Modus
Ausgabe: web/fotos.json mit Bild-URL (1280 px, upload.wikimedia.org), Autor, Lizenz, Quelle, Fokus,
         work/fotos/kontakt-<kategorie>.jpg: jedes Foto als Story- und Feed-Ausschnitt mit dem Fokus, zum Prüfen.
Nur CC0, Public Domain, CC BY und CC BY-SA werden übernommen; alles andere bricht mit Meldung ab.
Aufruf: python3 tools/fotos_bauen.py   (braucht Netz, fragt Commons nacheinander, nicht parallel)"""
import io, json, pathlib, re, sys, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = 'who-am-i-wrapped/2.0 (https://github.com/jd123123123123/who-am-i-wrapped)'
FREI = re.compile(r'^(cc0|public domain|pd|cc[ -]by(-sa)?[ -]\d(\.\d)?)', re.I)
API = 'https://commons.wikimedia.org/w/api.php'


def ohne_tags(s):
    s = re.sub(r'<[^>]*>', '', s or '')
    for a, b in (('&amp;', '&'), ('&quot;', '"'), ('&#039;', "'"), ('&#39;', "'"), ('&lt;', '<'), ('&gt;', '>')): s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()[:80]


def hole(url, tries=5):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                return r.read()
        except Exception as e:  # 429/5xx: warten
            print('  Commons:', e, '- warte'); time.sleep(5 + 10 * t)
    raise SystemExit('Commons antwortet nicht.')


def info(datei):
    titel = 'File:' + datei.removeprefix('File:')
    q = {'action': 'query', 'format': 'json', 'titles': titel, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata',
         'iiurlwidth': 1280, 'iiextmetadatafilter': 'LicenseShortName|Artist'}
    seite = next(iter(json.loads(hole(API + '?' + urllib.parse.urlencode(q)))['query']['pages'].values()))
    ii = (seite.get('imageinfo') or [None])[0]
    if not ii: raise SystemExit(f'Nicht gefunden: {titel}')
    lic = ohne_tags(ii['extmetadata'].get('LicenseShortName', {}).get('value'))
    rest = re.sub(r'^cc[ -]by(-sa)?', '', lic, flags=re.I)
    if not FREI.match(lic) or re.search(r'nc|nd', rest, re.I): raise SystemExit(f'Lizenz nicht frei genug: {titel} ({lic})')
    return {'bild': ii['thumburl'], 'autor': ohne_tags(ii['extmetadata'].get('Artist', {}).get('value')) or 'unbekannt',
            'lizenz': lic, 'quelle': ii['descriptionurl'], 'breite': ii['width'], 'hoehe': ii['height']}


def ausschnitt(img, w, h, fx, fy):
    s = max(w / img.width, h / img.height); sw, sh = w / s, h / s
    x = min(img.width - sw, max(0, img.width * fx - sw / 2)); y = min(img.height - sh, max(0, img.height * fy - sh / 2))
    return img.crop((int(x), int(y), int(x + sw), int(y + sh))).resize((w, h), Image.LANCZOS)


def main():
    auswahl, standard = {}, {}
    for f in sorted((ROOT / 'tools' / 'fotos').glob('auswahl-*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        standard.update(d.pop('standard', {}))
        for cat, m in d.items(): auswahl.setdefault(cat, {}).update(m)
    out = {'version': 1, 'hinweis': 'je Archetyp ein von Hand ausgesuchtes Foto (tools/fotos_bauen.py)', 'kategorien': {}, 'standard': {}}
    werk = ROOT / 'work' / 'fotos'; werk.mkdir(parents=True, exist_ok=True)
    try: font = ImageFont.truetype(str(ROOT / 'fonts' / 'Inter-Bold.ttf'), 18)
    except OSError: font = ImageFont.load_default()
    for cat in sorted(auswahl):
        kacheln = []
        for aid in sorted(auswahl[cat]):
            a = auswahl[cat][aid]
            i = info(a['datei']); fx, fy = (float(x) for x in (a.get('fokus') or '0.5,0.5').split(','))
            i['fokus'] = {'x': fx, 'y': fy}; i.pop('breite'); i.pop('hoehe')
            out['kategorien'].setdefault(cat, {})[aid] = i
            img = Image.open(io.BytesIO(hole(i['bild']))).convert('RGB'); time.sleep(0.5)
            k = Image.new('RGB', (290, 330), '#111')
            k.paste(ausschnitt(img, 135, 240, fx, fy), (5, 5)); k.paste(ausschnitt(img, 140, 175, fx, fy), (145, 5))
            ImageDraw.Draw(k).text((6, 250), aid + '\n' + a.get('warum', '')[:30] + '\n' + i['lizenz'], fill='#eee', font=font)
            kacheln.append(k)
            print(f'{cat} {aid}: {a["datei"]} ({i["lizenz"]})')
        bogen = Image.new('RGB', (4 * 295, ((len(kacheln) + 3) // 4) * 335), '#333')
        for n, k in enumerate(kacheln): bogen.paste(k, ((n % 4) * 295, (n // 4) * 335))
        bogen.save(werk / f'kontakt-{cat}.jpg', quality=88)
    for cat, aid in standard.items():
        if aid in out['kategorien'].get(cat, {}): out['standard'][cat] = out['kategorien'][cat][aid]
    (ROOT / 'web' / 'fotos.json').write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    print('web/fotos.json:', sum(len(v) for v in out['kategorien'].values()), 'Fotos; Kontaktbögen in', werk)


if __name__ == '__main__':
    main()
