#!/usr/bin/env python3
"""Baut poster.html: eine einzige Datei mit eingebetteten Schriften und Engine.
Aufruf: python3 tools/build.py"""
import base64, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = {  # CSS-Familie -> Datei
    'PCond': 'Archivo-CondensedBlack.ttf', 'PExp': 'Archivo-ExpandedExtraBold.ttf',
    'PMed': 'Archivo-Medium.ttf', 'PXB': 'Archivo-ExtraBold.ttf',
    'PInterR': 'Inter-Regular.ttf', 'PInterB': 'Inter-Bold.ttf',
    'PMono': 'SpaceMono-Regular.ttf', 'PMonoB': 'SpaceMono-Bold.ttf',
    'PAnton': 'Anton-Regular.ttf', 'PExpBlack': 'Archivo-ExpandedBlack.ttf', 'PWideLight': 'Archivo-WideLight.ttf',
    'PBric': 'BricolageGrotesque-CondensedExtraBold.ttf', 'PSerifIt': 'InstrumentSerif-Italic.ttf',
    'PTitelWeit': 'Archivo-ExpandedSemiBold.ttf', 'PBill': 'Archivo-CondensedRegular.ttf', 'PBillB': 'Archivo-CondensedSemiBold.ttf',
}
css = []
for fam, datei in FONTS.items():
    b64 = base64.b64encode((ROOT / 'fonts' / datei).read_bytes()).decode()
    css.append(f"@font-face{{font-family:{fam};src:url(data:font/ttf;base64,{b64}) format('truetype');font-display:block}}")
html = (ROOT / 'src' / 'ui.html').read_text()
tmdb = 'data:image/svg+xml;base64,' + base64.b64encode((ROOT / 'assets' / 'tmdb-logo-blue-short.svg').read_bytes()).decode()
# Stabil-Modus: der eingefrorene Katalog, gzip als base64 in <script type="application/octet-stream">.
# Der Browser entpackt ihn erst, wenn jemand Stabil wählt (DecompressionStream), so bleibt die Seite schnell.
kat = ROOT / 'skills' / 'who-am-i-wrapped' / 'assets' / 'katalog' / 'v1'
blobs = []
if (kat / 'manifest.json').exists():
    blobs.append('<script type="application/json" id="katalog-manifest">' + (kat / 'manifest.json').read_text().replace('</', '<\\/') + '</script>')
    for f in sorted(kat.glob('*.json.gz')):
        blobs.append(f'<script type="application/octet-stream" id="katalog-{f.name[:-8]}">' + base64.b64encode(f.read_bytes()).decode() + '</script>')
html = (html.replace('/*FONTS*/', '\n'.join(css)).replace('/*DATEN*/', (ROOT / 'src' / 'daten.js').read_text())
        .replace('/*ENGINE*/', (ROOT / 'src' / 'engine.js').read_text()).replace('TMDB_LOGO_DATA', tmdb)
        .replace('<!--KATALOG-->', '\n'.join(blobs)))
(ROOT / 'poster.html').write_text(html)
print('poster.html', round(len(html) / 1024), 'KB')

# Der Skill bringt den Story-Player mit (nur die Schriften für Cover und Ende). scripts/story.py setzt die fertig
# gerenderten Poster an /*STORY_DATA*/ ein: die Seite spielt sie ab und speichert genau diese Dateien.
story_css = [c for c in css if c.split(':', 1)[1].split(';', 1)[0] in ('PCond', 'PXB', 'PInterR', 'PInterB', 'PMono')]
story = (ROOT / 'src' / 'story.html').read_text().replace('/*FONTS*/', '\n'.join(story_css))
(ROOT / 'skills' / 'who-am-i-wrapped' / 'assets' / 'story.html').write_text(story)
print('skills/who-am-i-wrapped/assets/story.html', round(len(story) / 1024), 'KB')

# Der Skill bringt die Prompts mit, eine Datei je Sprache: references/prompt.en.md aus PROMPT.en.md,
# references/prompt.de.md aus PROMPT.md. Ein Lauf liest nur seine Sprache.
def ohne_kopf(text):
    return '\n'.join(text.splitlines()[3:]).strip() + '\n'  # Titel und Sprach-Link weglassen
REFS = ROOT / 'skills' / 'who-am-i-wrapped' / 'references'
(REFS / 'prompt.md').unlink(missing_ok=True)
for lang, quelle, titel in (('en', 'PROMPT.en.md', 'Prompts for any AI with memory'), ('de', 'PROMPT.md', 'Prompts für jede KI mit Erinnerung')):
    ref = f'# {titel}\n\nGenerated from {quelle} by tools/build.py.\n\n' + ohne_kopf((ROOT / quelle).read_text())
    (REFS / f'prompt.{lang}.md').write_text(ref)
print('references/prompt.en.md, prompt.de.md')

# web/: die statische Seite „Ein Prompt, ein Link“. Kein Build beim Hosten nötig: die Kopien hier werden
# mit eingecheckt (CI prüft, dass sie aktuell sind). Quelle bleibt src/ bzw. fonts/ bzw. der Katalog.
import shutil
WEB = ROOT / 'web'
(WEB / 'fonts').mkdir(parents=True, exist_ok=True)
for name in ('engine.js', 'daten.js'):
    (WEB / name).write_text('/* Kopie von src/' + name + ' (tools/build.py). Nicht hier ändern. */\n' + (ROOT / 'src' / name).read_text())
fcss = []
for fam, datei in FONTS.items():
    shutil.copyfile(ROOT / 'fonts' / datei, WEB / 'fonts' / datei)
    fcss.append(f"@font-face{{font-family:{fam};src:url(fonts/{datei}) format('truetype');font-display:block}}")
(WEB / 'fonts.css').write_text('/* erzeugt von tools/build.py */\n' + '\n'.join(fcss) + '\n')
for lic in sorted((ROOT / 'fonts').glob('*.txt')):
    shutil.copyfile(lic, WEB / 'fonts' / lic.name)
if (kat / 'manifest.json').exists():
    wk = WEB / 'katalog' / 'v1'; wk.mkdir(parents=True, exist_ok=True)
    for f in [kat / 'manifest.json', *sorted(kat.glob('*.json.gz'))]:
        shutil.copyfile(f, wk / f.name)
print('web/ aktualisiert')
