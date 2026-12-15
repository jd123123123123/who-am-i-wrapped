"""Liest die Antwort einer KI tolerant ein und bringt sie in eine feste Form.

Akzeptiert: Code-Zäune (```json), Text vor und nach dem JSON, deutsche und englische Schlüssel,
flache ({"film": ..., "tier": ...}) und verschachtelte ({"antworten": {...}, "gruende": {...}}) Formen,
je Antwort ein Objekt ({"film": {"antwort": ..., "grund": ..., "erklaerung": ..., "moment": ...}}),
fehlende Felder, Kommas am Ende und typografische Anführungszeichen um Schlüssel.

Dieselben Regeln stehen in src/engine.js (lesen); tests/fixtures/parse/ prüft beide mit denselben Fällen.
"""
import json, re

KEYS = ['film', 'animal', 'weather', 'colour', 'scent', 'city', 'song', 'season', 'drink', 'word']
DE_KEYS = {'film': 'film', 'animal': 'tier', 'weather': 'wetter', 'colour': 'farbe', 'scent': 'duft', 'city': 'stadt',
           'song': 'song', 'season': 'jahreszeit', 'drink': 'getraenk', 'word': 'wort'}
CATEGORY_NAMES = {
    'de': {'film': 'Film', 'animal': 'Tier', 'weather': 'Wetter', 'colour': 'Farbe', 'scent': 'Duft', 'city': 'Stadt',
           'song': 'Song', 'season': 'Jahreszeit', 'drink': 'Getränk', 'word': 'Wort'},
    'en': {'film': 'Film', 'animal': 'Animal', 'weather': 'Weather', 'colour': 'Colour', 'scent': 'Scent', 'city': 'City',
           'song': 'Song', 'season': 'Season', 'drink': 'Drink', 'word': 'Word'},
}
CAT_ALIAS = {
    'film': 'film', 'movie': 'film', 'filme': 'film',
    'animal': 'animal', 'tier': 'animal',
    'weather': 'weather', 'wetter': 'weather',
    'colour': 'colour', 'color': 'colour', 'farbe': 'colour',
    'scent': 'scent', 'smell': 'scent', 'fragrance': 'scent', 'duft': 'scent', 'geruch': 'scent',
    'city': 'city', 'stadt': 'city',
    'song': 'song', 'lied': 'song', 'track': 'song',
    'season': 'season', 'jahreszeit': 'season',
    'drink': 'drink', 'beverage': 'drink', 'getraenk': 'drink',
    'word': 'word', 'wort': 'word', 'word_of_the_year': 'word', 'wort_des_jahres': 'word', 'jahreswort': 'word',
}
FIELD_ALIAS = {
    'answer': ('antworten', 'answers', 'antwort', 'answer'),
    'reason': ('gruende', 'reasons', 'grund', 'reason', 'begruendungen', 'begruendung', 'warum', 'why'),
    'explanation': ('erklaerungen', 'explanations', 'erklaerung', 'explanation', 'details'),
    'moment': ('momente', 'moments', 'moment', 'zitate', 'quotes', 'zitat', 'quote', 'erinnerung', 'memory', 'beleg', 'evidence'),
}
KI_KEYS = ('ki', 'assistant', 'ai', 'model', 'modell', 'quelle', 'source')
MAX_QUOTE_WORDS = 20
# Grobe Warnliste für Zitate. Sie ersetzt nicht das Hinsehen, sie lenkt den Blick auf die heiklen Stellen.
SENSITIVE = re.compile(
    r'(krank|diagnos|therap|depress|angststör|panikattack|medikament|tablette|arzt|ärzt|klinik|krankenhaus|schwanger|'
    r'gehalt|schulden|kredit|miete|kontostand|pleite|insolven|steuer|€|\$|euro\b|'
    r'trennung|scheidung|affäre|freundin|freund\b|ehefrau|ehemann|ex-|\bex\b|dating|sex|'
    r'adresse|straße|strasse|wohne in|hausnummer|passwort|\bpin\b|iban|telefonnummer|handynummer|'
    r'vertraulich|nda\b|\bkund(e|in)|chef|chefin|kündig|abmahnung|'
    r'illness|diagnos|therapy|therapist|depress|anxiety|medication|doctor|hospital|pregnan|'
    r'salary|debt|loan|\brent\b|bank account|broke\b|divorce|breakup|girlfriend|boyfriend|wife|husband|'
    r'address|street|password|phone number|confidential|client|my boss|boss\b|fired\b|lawsuit|religi|kirche|church|moschee|mosque|politi|partei\b|wahlkampf|\belection)', re.I)
_UML = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss', 'Ä': 'ae', 'Ö': 'oe', 'Ü': 'ue'})


def slug(k):
    s = str(k).translate(_UML).lower()
    s = re.sub(r'[^a-z0-9]+', '_', s).strip('_')
    s = re.sub(r'_(19|20)\d\d$', '', s)  # "wort_2026" -> "wort"
    return s


def _candidates(text):
    """Alle ausgewogenen {...}-Blöcke im Text, Zeichenketten werden beachtet."""
    out, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(text):
        if in_str:
            if esc: esc = False
            elif ch == '\\': esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch == '{':
            if depth == 0: start = i
            depth += 1
        elif ch == '}' and depth:
            depth -= 1
            if depth == 0: out.append(text[start:i + 1])
    return out


def _loads(s):
    for fix in (lambda x: x,
                lambda x: re.sub(r',\s*([}\]])', r'\1', x),
                lambda x: re.sub(r',\s*([}\]])', r'\1', x.replace('“', '"').replace('”', '"').replace('„', '"'))):
        try:
            return json.loads(fix(s))
        except (ValueError, TypeError):
            pass
    return None


def extract_json(text):
    """Das JSON-Objekt aus einer KI-Antwort; None, wenn keins zu finden ist. Bei mehreren Blöcken gewinnt der
    größte, der sich lesen lässt (Antwort-JSON statt Beispiel-Schnipsel)."""
    if isinstance(text, dict): return text
    if not isinstance(text, str): return None
    t = text.lstrip('﻿').strip()
    t = re.sub(r'```[a-zA-Z]*\s*', '', t)
    whole = _loads(t)
    if isinstance(whole, dict): return whole
    best = None
    for c in _candidates(t):
        v = _loads(c)
        if isinstance(v, dict) and (best is None or len(c) > best[0]): best = (len(c), v)
    return best[1] if best else None


def _text(v):
    if v is None: return ''
    if isinstance(v, (list, tuple)): v = ' '.join(str(x) for x in v)
    return re.sub(r'\s+', ' ', str(v)).strip()


def _cat(k):
    return CAT_ALIAS.get(slug(k))


def _field(k):
    s = slug(k)
    return next((f for f, names in FIELD_ALIAS.items() if s in names), None)


def parse(obj):
    """Feste Form: {"answers", "reasons", "explanations", "moments": {kategorie: text}, "ki", "handle", "year",
    "lang", "quotes"}. Unbekanntes wird ignoriert, fehlende Felder bleiben leer."""
    data = extract_json(obj) if not isinstance(obj, dict) else obj
    out = {'answers': {}, 'reasons': {}, 'explanations': {}, 'moments': {}, 'ki': '', 'handle': '', 'year': None,
           'lang': None, 'quotes': True, 'example': False}
    if not isinstance(data, dict):
        out['lang'] = 'en'
        return out
    german = False
    target = {'answer': 'answers', 'reason': 'reasons', 'explanation': 'explanations', 'moment': 'moments'}

    def take(cat, value):
        if isinstance(value, dict):  # {"antwort": ..., "grund": ...}
            for k, v in value.items():
                f = _field(k)
                if f and _text(v): out[target[f]][cat] = _text(v)
        elif _text(value):
            out['answers'][cat] = _text(value)

    items = data.get('items') or data.get('eintraege') or data.get('antwortliste')
    if isinstance(items, list):  # [{"kategorie": "film", "antwort": ...}, ...]
        for it in items:
            if isinstance(it, dict):
                name = it.get('kategorie') or it.get('category') or it.get('frage') or ''
                c = _cat(name)
                if slug(name) in DE_KEYS.values() and slug(name) not in ('film', 'song') or 'kategorie' in it: german = True
                if c: take(c, it)
    for k, v in data.items():
        c, f, s = _cat(k), _field(k), slug(k)
        if s in DE_KEYS.values() and s not in ('film', 'song'): german = True
        if c:
            take(c, v)
        elif f and isinstance(v, dict):
            if s in ('antworten', 'gruende', 'erklaerungen', 'momente', 'zitate'): german = True
            for kk, vv in v.items():
                cc = _cat(kk)
                if not cc: continue
                if f == 'answer': take(cc, vv)
                elif _text(vv): out[target[f]][cc] = _text(vv)
                if slug(kk) in DE_KEYS.values() and slug(kk) not in ('film', 'song'): german = True
        elif s in KI_KEYS and isinstance(v, str):
            out['ki'] = _text(v)
        elif s in ('handle', 'instagram', 'name_tag'):
            out['handle'] = _text(v)
        elif s in ('year', 'jahr'):
            try: out['year'] = int(v)
            except (TypeError, ValueError): pass
        elif s in ('lang', 'sprache', 'language') and str(v).lower()[:2] in ('de', 'en'):
            out['lang'] = str(v).lower()[:2]
        elif s in ('beispiel', 'example', 'fiktiv', 'fictional'):
            out['example'] = bool(v)
        elif s in ('zitate_weglassen', 'no_quotes'):
            out['quotes'] = not bool(v)
        elif s in ('zitate_zeigen', 'quotes_on', 'show_quotes'):
            out['quotes'] = bool(v)
    if out['lang'] is None: out['lang'] = 'de' if german else 'en'
    for k in ('farbeHex', 'farbe_hex', 'colour_hex'):
        if isinstance(data.get(k), str) and re.fullmatch(r'#[0-9a-fA-F]{6}', data[k]): out['colour_hex'] = data[k].upper()
    for k in ('modus', 'katalog', 'archetypen'):
        if data.get(k): out[k] = data[k]
    return out


def shorten(text, n=MAX_QUOTE_WORDS):
    """Höchstens n Wörter; längere Zitate enden mit „…“ (und bleiben so erkennbar gekürzt)."""
    w = _text(text).split()
    if len(w) <= n: return ' '.join(w)
    return ' '.join(w[:n]).rstrip(',;:.–-') + ' …'


def sensitive(text):
    """Treffer der Warnliste (Gesundheit, Geld, Beziehungen, Adressen, Arbeit), als Liste von Wörtern."""
    return sorted({m.group(0).lower() for m in SENSITIVE.finditer(text or '')})


def quote_review(parsed, lang='de'):
    """Alle Zitate zum Prüfen vor dem Rendern: [(kategorie, gekürzter Text, Warnwörter)]."""
    return [(c, shorten(parsed['moments'][c]), sensitive(parsed['moments'][c])) for c in KEYS if parsed['moments'].get(c)]


def ki_name(parsed, default='ChatGPT'):
    return parsed.get('ki') or default
