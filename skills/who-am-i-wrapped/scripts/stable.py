#!/usr/bin/env python3
"""Stabil-Modus: aus einem Merkmalsprofil werden die zehn Antworten per Code bestimmt, nicht von der KI.

  python3 stable.py profil-1.json [profil-2.json profil-3.json] --out answers.json [--frozen profil.json]

Ablauf:
  1. Die KI gibt ein Profil aus (Prompt A in references/prompt.<lang>.md): 10 feste Merkmale, je Wert 1-5 + Beleg.
  2. Mehrere Läufe (z. B. 3) werden pro Merkmal zum Median zusammengefasst (bei gerader Anzahl der untere).
  3. Je Kategorie: zuerst der nächste Archetyp (Cluster), dann darin der nächste Eintrag mit Bekanntheitsbonus.
     Nur ganze Zahlen, Gleichstand -> der bekanntere Eintrag (mehr Wikidata-Sitelinks), dann der alphabetisch erste. Python und poster.html rechnen identisch.
  4. --frozen: ein früher gespeichertes profil.json. Gleiches Profil = gleiches Ergebnis. Weicht das neue Profil ab,
     zeigt das Skript, welche Werte sich geändert haben und welche Antworten deshalb wechseln würden. Ohne --update
     bleibt das eingefrorene Profil gültig (Hysterese: knappe Wechsel werden zugunsten des alten Ergebnisses entschieden).

Schreibt answers.json (Antworten + Katalogversion, ohne Begründungen; die schreibt danach Prompt B) und profil.json.
"""
import argparse, gzip, hashlib, json, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
CATALOG_DIR = HERE.parent / 'assets' / 'katalog' / 'v1'
sys.path.insert(0, str(HERE))
import answers as A  # noqa: E402

# Zehn feste Merkmale. Skala 1-5, 3 = Mitte. Die Schlüssel sind ASCII und Teil des Katalogformats.
TRAITS = [
    # key,       Deutsch,               English,                 Pol 1 (de, en),               Pol 5 (de, en)
    ('neugier',  'Neugier',             'Curiosity',             ('beständig', 'steady'),       ('neugierig', 'curious')),
    ('tempo',    'Tempo',               'Pace',                  ('gemächlich', 'unhurried'),   ('schnell', 'fast')),
    ('energie',  'Ruhe ↔ Energie',      'Calm ↔ Energy',         ('ruhig', 'calm'),             ('energiegeladen', 'energetic')),
    ('gefuehl',  'Kopf ↔ Gefühl',       'Head ↔ Heart',          ('rational', 'rational'),      ('gefühlvoll', 'emotional')),
    ('gesellig', 'Allein ↔ Gesellig',   'Solitary ↔ Social',     ('eigenständig', 'independent'), ('gesellig', 'social')),
    ('risiko',   'Risiko',              'Risk',                  ('vorsichtig', 'careful'),     ('wagemutig', 'bold')),
    ('waerme',   'Ästhetik kühl ↔ warm', 'Aesthetic cool ↔ warm', ('kühl', 'cool'),             ('warm', 'warm')),
    ('spontan',  'Struktur ↔ Spontan',  'Structure ↔ Spontaneity', ('strukturiert', 'structured'), ('spontan', 'spontaneous')),
    ('urban',    'Natur ↔ Stadt',       'Nature ↔ City',         ('naturverbunden', 'outdoorsy'), ('urban', 'urban')),
    ('humor',    'Ernst ↔ Verspielt',   'Serious ↔ Playful',     ('ernst', 'serious'),          ('verspielt', 'playful')),
]
TRAIT_KEYS = [t[0] for t in TRAITS]
TRAIT_ALIAS = {
    'curiosity': 'neugier', 'pace': 'tempo', 'speed': 'tempo', 'energy': 'energie', 'ruhe_energie': 'energie',
    'emotion': 'gefuehl', 'gefühl': 'gefuehl', 'head_heart': 'gefuehl', 'kopf_gefuehl': 'gefuehl', 'feeling': 'gefuehl',
    'social': 'gesellig', 'sociability': 'gesellig', 'risk': 'risiko', 'warmth': 'waerme', 'wärme': 'waerme',
    'aesthetic': 'waerme', 'aesthetik': 'waerme', 'ästhetik': 'waerme', 'spontaneity': 'spontan', 'struktur': 'spontan',
    'structure': 'spontan', 'nature_city': 'urban', 'natur_stadt': 'urban', 'city': 'urban', 'stadt': 'urban',
    'playfulness': 'humor', 'playful': 'humor', 'verspielt': 'humor', 'ernst': 'humor',
}
# Welche Merkmale je Kategorie zählen (5 von 10). Begründung in docs: nur Merkmale, zu denen die Kategorie
# eine natürliche Aussage hat (eine Stadt ist eher urban oder nicht, ein Getränk eher schnell oder gemächlich).
CATEGORY_TRAITS = {
    'film':    ['neugier', 'gefuehl', 'risiko', 'humor', 'energie'],
    'animal':  ['gesellig', 'energie', 'risiko', 'spontan', 'humor'],
    'weather': ['energie', 'waerme', 'tempo', 'gefuehl', 'spontan'],
    'colour':  ['waerme', 'energie', 'gefuehl', 'humor', 'risiko'],
    'scent':   ['waerme', 'gefuehl', 'urban', 'energie', 'neugier'],
    'city':    ['urban', 'gesellig', 'waerme', 'tempo', 'neugier'],
    'song':    ['energie', 'gefuehl', 'tempo', 'humor', 'gesellig'],
    'season':  ['waerme', 'energie', 'gesellig', 'gefuehl', 'neugier'],
    'drink':   ['energie', 'tempo', 'waerme', 'gesellig', 'humor'],
    'word':    ['neugier', 'risiko', 'energie', 'spontan', 'gefuehl'],
}
CATEGORIES = list(CATEGORY_TRAITS)
# Gewicht der Bekanntheit: Wertung = 2 * Abstand² - Bonus (Bonus 0..4). Ein sehr bekannter Eintrag schlägt also
# einen unbekannten, der um höchstens 2 Einheiten Abstand² näher liegt.
DIST_WEIGHT = 2
# Hysterese: das alte Ergebnis bleibt, solange es höchstens so viel schlechter ist als das neue beste.
HYST_ARCHETYPE = 8   # im verdoppelten Raum (Abstand² zu 2·Zentrum)
HYST_ITEM = 4


def load_catalog(path=CATALOG_DIR):
    path = pathlib.Path(path)
    manifest = json.loads((path / 'manifest.json').read_text(encoding='utf-8'))
    cats = {}
    for cat, meta in manifest['kategorien'].items():
        data = (path / meta['datei']).read_bytes()
        if hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise SystemExit(f'Katalog {meta["datei"]}: Prüfsumme stimmt nicht, Datei ist verändert.')
        cats[cat] = json.loads(gzip.decompress(data))
    return {'version': manifest['version'], 'kennung': manifest['kennung'], 'kategorien': cats}


def clamp(v):
    try:
        v = int(round(float(str(v).replace(',', '.'))))
    except (TypeError, ValueError):
        return None
    return max(1, min(5, v))


def parse_profile(obj):
    """Ein Profil aus beliebiger KI-Antwort: Text mit JSON, {"profil": {...}} oder flach; je Merkmal eine Zahl
    oder {"wert"/"score"/"value": n, "beleg"/"evidence": "..."}. Gibt {key: {"wert": int, "beleg": str}} zurück;
    fehlende Merkmale fehlen (sie zählen später als 3)."""
    if isinstance(obj, str):
        obj = A.extract_json(obj)
    if not isinstance(obj, dict):
        return {}
    src = obj
    for k in ('profil', 'profile', 'merkmale', 'traits'):
        if isinstance(obj.get(k), dict): src = obj[k]; break
    out = {}
    for k, v in src.items():
        key = A.slug(k)
        key = TRAIT_ALIAS.get(key, key)
        if key not in TRAIT_KEYS: continue
        beleg = ''
        if isinstance(v, dict):
            beleg = str(next((v[x] for x in ('beleg', 'evidence', 'begruendung', 'reason', 'grund') if v.get(x)), '')).strip()
            v = next((v[x] for x in ('wert', 'score', 'value', 'punkte', 'zahl') if x in v), None)
        w = clamp(v)
        if w is not None:
            out[key] = {'wert': w, 'beleg': beleg}
    return out


def median_profile(profiles):
    """Median je Merkmal über mehrere Läufe (bei gerader Anzahl der untere). Der Beleg kommt aus dem ersten Lauf,
    dessen Wert dem Median entspricht."""
    out = {}
    for k in TRAIT_KEYS:
        vals = [(p[k]['wert'], p[k].get('beleg', '')) for p in profiles if k in p]
        if not vals: continue
        s = sorted(v for v, _ in vals)
        m = s[(len(s) - 1) // 2]
        out[k] = {'wert': m, 'beleg': next(b for v, b in vals if v == m)}
        if len(vals) > 1: out[k]['laeufe'] = [v for v, _ in vals]
    return out


def values(profile):
    return {k: (profile[k]['wert'] if k in profile else 3) for k in TRAIT_KEYS}


def _vec(cat_data, vals):
    return [vals[k] for k in cat_data['merkmale']]


def match(cat_data, vals, prev=None):
    """Archetyp und Eintrag für ein Profil (vals: {key: 1..5}). prev = früheres Ergebnis {"archetyp", "id"} für
    die Hysterese, oder None. Rein ganzzahlig; Gleichstand -> kleinerer Index (Einträge sind nach Bekanntheit, dann alphabetisch sortiert)."""
    p = _vec(cat_data, vals)
    best_a, best_d, ad = 0, None, []
    for i, a in enumerate(cat_data['archetypen']):
        d = sum((2 * x - c) ** 2 for x, c in zip(p, a['c2']))
        ad.append(d)
        if best_d is None or d < best_d: best_a, best_d = i, d
    if prev:
        pi = next((i for i, a in enumerate(cat_data['archetypen']) if a['id'] == prev.get('archetyp')), None)
        if pi is not None and ad[pi] <= best_d + HYST_ARCHETYPE: best_a = pi
    best_i, best_s, scores = None, None, {}
    for i, e in enumerate(cat_data['eintraege']):
        if e[5] != best_a: continue
        v = e[3]
        d = sum((x - int(c)) ** 2 for x, c in zip(p, v))
        s = DIST_WEIGHT * d - e[4]
        scores[e[0]] = s
        if best_s is None or s < best_s: best_i, best_s = i, s
    if prev and prev.get('id') in scores and scores[prev['id']] <= best_s + HYST_ITEM:
        best_i = next(i for i, e in enumerate(cat_data['eintraege']) if e[0] == prev['id'])
    return best_a, best_i


def result(catalog, vals, lang='de', prev=None):
    """Alle zehn Kategorien. prev = {"film": {"archetyp":..., "id":...}, ...} oder None."""
    out = {}
    for cat in CATEGORIES:
        c = catalog['kategorien'].get(cat)
        if not c: continue
        a, i = match(c, vals, (prev or {}).get(cat))
        e, arch = c['eintraege'][i], c['archetypen'][a]
        out[cat] = {'id': e[0], 'name': e[1] if lang == 'de' else e[2], 'de': e[1], 'en': e[2],
                    'archetyp': arch['id'], 'archetyp_name': arch['de' if lang == 'de' else 'en']}
        if len(e) > 6 and e[6]: out[cat]['extra'] = e[6]
    return out


def diff(catalog, old_vals, new_vals, old_result, lang='de'):
    """Was ändert sich zwischen zwei Profilen? Liste von Sätzen, z. B.
    'Neugier: 4 → 5. Film wechselt von Arrival zu Interstellar.'"""
    new_result = result(catalog, new_vals, lang, old_result)  # mit Hysterese: genau das, was --update übernähme
    names = {k: (de, en) for k, de, en, *_ in TRAITS}
    cat_names = A.CATEGORY_NAMES[lang]
    lines = []
    changed = [k for k in TRAIT_KEYS if old_vals[k] != new_vals[k]]
    for k in changed:
        affected = [c for c in CATEGORIES if k in CATEGORY_TRAITS[c] and c in new_result and c in old_result
                    and new_result[c]['id'] != old_result[c]['id']]
        lab = names[k][0 if lang == 'de' else 1]
        up = new_vals[k] > old_vals[k]
        verb = ('gestiegen' if up else 'gesunken') if lang == 'de' else ('went up' if up else 'went down')
        s = (f'{lab} ist von {old_vals[k]} auf {new_vals[k]} {verb}' if lang == 'de'
             else f'{lab} {verb} from {old_vals[k]} to {new_vals[k]}')
        if affected:
            parts = [(f'{cat_names[c]} wechselt von {old_result[c]["name"]} zu {new_result[c]["name"]}' if lang == 'de'
                      else f'{cat_names[c]} changes from {old_result[c]["name"]} to {new_result[c]["name"]}') for c in affected]
            s += ' → ' + '; '.join(parts)
        lines.append(s + '.')
    return lines


def measure(catalog, runs=1000, seed=1):
    """Stabilität unter Rauschen: zufällige Profile, ein Merkmal ±1. Gemessen je Kategorie, getrennt für
    Archetyp und Eintrag, mit und ohne Hysterese, einmal für ein beliebiges der 10 Merkmale und einmal nur
    für eines der 5 Merkmale, die in der Kategorie zählen (strengerer Fall)."""
    rnd = random.Random(seed)
    cases = []
    for _ in range(runs):
        v = {k: rnd.randint(1, 5) for k in TRAIT_KEYS}
        k_any = rnd.choice(TRAIT_KEYS)
        cases.append((v, k_any, rnd.random() < 0.5, rnd.random()))
    rep = {'laeufe': runs, 'seed': seed, 'katalog': catalog['kennung'], 'kategorien': {}}
    tot = collections_counter()
    for cat, c in catalog['kategorien'].items():
        n = collections_counter()
        for v, k_any, up, r in cases:
            k_rel = c['merkmale'][int(r * 5)]
            base = match(c, v)
            prev = {'archetyp': c['archetypen'][base[0]]['id'], 'id': c['eintraege'][base[1]][0]}
            for label, k in (('beliebig', k_any), ('relevant', k_rel)):
                w = dict(v); step = 1 if up else -1
                if not 1 <= w[k] + step <= 5: step = -step
                w[k] += step
                for hy in (False, True):
                    a, i = match(c, w, prev if hy else None)
                    key = f'{label}_{"mit" if hy else "ohne"}_hysterese'
                    n[key + '_archetyp'] += a == base[0]
                    n[key + '_eintrag'] += i == base[1]
        reach = len({match(c, {k: x for k, x in zip(TRAIT_KEYS, vals)})[1] for vals in _grid(c)})
        rep['kategorien'][cat] = {k: round(x / runs, 3) for k, x in sorted(n.items())}
        rep['kategorien'][cat].update({'eintraege': len(c['eintraege']), 'archetypen': len(c['archetypen']),
                                       'erreichbare_eintraege': reach})
        for k, x in n.items(): tot[k] += x
    rep['mittel'] = {k: round(x / runs / len(catalog['kategorien']), 3) for k, x in sorted(tot.items())}
    return rep


def collections_counter():
    import collections
    return collections.Counter()


def _grid(c):
    """Alle 5^5 Kombinationen der fünf Merkmale einer Kategorie (die übrigen auf 3)."""
    import itertools
    idx = [TRAIT_KEYS.index(k) for k in c['merkmale']]
    for combo in itertools.product(range(1, 6), repeat=5):
        vals = [3] * len(TRAIT_KEYS)
        for j, x in zip(idx, combo): vals[j] = x
        yield vals


def freeze(profile, res, catalog, ki='', runs=1):
    return {'format': 'wer-bin-ich-profil-1', 'katalog': catalog['kennung'], 'ki': ki, 'laeufe': runs,
            'profil': profile, 'ergebnis': {c: {'archetyp': r['archetyp'], 'id': r['id'], 'name': r['name']}
                                           for c, r in res.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('profile', nargs='*', help='eine oder mehrere KI-Antworten mit Profil (JSON oder Text mit JSON)')
    ap.add_argument('--measure', type=int, metavar='N', help='nur messen: Stabilität über N zufällige Profile mit ±1 Rauschen')
    ap.add_argument('--frozen', help='eingefrorenes profil.json aus einem früheren Lauf')
    ap.add_argument('--update', action='store_true', help='das neue Profil übernehmen, auch wenn es abweicht')
    ap.add_argument('--lang', choices=['de', 'en'], default='de')
    ap.add_argument('--out', default='answers.json')
    ap.add_argument('--profile-out', default='profil.json')
    a = ap.parse_args(argv)
    cat = load_catalog()
    if a.measure:
        print(json.dumps(measure(cat, runs=a.measure), ensure_ascii=False, indent=1))
        return
    if not a.profile: ap.error('mindestens eine Profil-Datei angeben (oder --measure N)')
    texts = [pathlib.Path(p).read_text(encoding='utf-8') for p in a.profile]
    profs = [parse_profile(t) for t in texts]
    profs = [p for p in profs if p]
    if not profs: sys.exit('Kein Profil gefunden: die Datei braucht ein JSON mit den zehn Merkmalen (Prompt A).')
    ki = next((A.extract_json(t).get('ki') or A.extract_json(t).get('assistant') for t in texts
               if isinstance(A.extract_json(t), dict) and (A.extract_json(t).get('ki') or A.extract_json(t).get('assistant'))), '')
    prof = median_profile(profs)
    missing = [k for k in TRAIT_KEYS if k not in prof]
    if missing: print('Hinweis: fehlende Merkmale zählen als 3:', ', '.join(missing))
    vals = values(prof)
    prev = None
    if a.frozen and pathlib.Path(a.frozen).exists():
        old = json.loads(pathlib.Path(a.frozen).read_text(encoding='utf-8'))
        if old.get('katalog') != cat['kennung']:
            print(f'Hinweis: eingefroren mit Katalog {old.get("katalog")}, jetzt {cat["kennung"]}.')
        old_vals = values(old['profil'])
        if old_vals == vals and old.get('katalog') == cat['kennung']:
            print('Gleiches Profil = gleiches Ergebnis.')
        elif old_vals == vals:
            print('Gleiches Profil, aber ein anderer Katalog: einzelne Antworten können sich ändern.')
        else:
            print('Das Profil hat sich geändert:')
            for line in diff(cat, old_vals, vals, old['ergebnis'], a.lang): print('  ' + line)
            if not a.update:
                print('Das eingefrorene Profil bleibt gültig. Mit --update übernimmst du das neue.')
                prof, vals = old['profil'], old_vals
        prev = old['ergebnis']
    res = result(cat, vals, a.lang, prev)
    data = {'antworten' if a.lang == 'de' else 'answers': {(A.DE_KEYS[c] if a.lang == 'de' else c): r['name'] for c, r in res.items()},
            'lang': a.lang, 'ki': ki, 'modus': 'stabil', 'katalog': cat['kennung'],
            'archetypen': {c: r['archetyp_name'] for c, r in res.items()}}
    colour = res.get('colour', {}).get('extra')
    if colour: data['farbeHex'] = colour
    pathlib.Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    pathlib.Path(a.profile_out).write_text(json.dumps(freeze(prof, res, cat, ki, len(profs)), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for c, r in res.items(): print(f'{A.CATEGORY_NAMES[a.lang][c]:12} {r["name"]}  ({r["archetyp_name"]})')
    print(f'Katalog {cat["kennung"]} · {a.out} · {a.profile_out}')


if __name__ == '__main__':
    main()
