"""Wikidata-Abfragen für den Katalog (CC0). Nur Text: Q-ID, Bezeichnungen, Metadaten.

Jede Kategorie hat eine Grundabfrage (welche Einträge, mit Sitelinks als Bekanntheitsmaß) und
eine Detailabfrage, die in Blöcken von 250 Q-IDs läuft (VALUES), damit nichts in das 60-s-Limit
des Query Service läuft. Abfragen laufen nacheinander, mit Pause, wie Wikimedia es verlangt.
"""
import json, pathlib, time, urllib.parse, urllib.request

ENDPOINT = 'https://query.wikidata.org/sparql'
UA = 'who-am-i-wrapped-catalog-build/2.0 (open-source; https://github.com/jd123123123123/who-am-i-wrapped)'

LABELS = '''
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
  OPTIONAL { ?item rdfs:label ?de FILTER(LANG(?de) = "de") }'''

# Grundabfragen. {sl} = Mindestzahl Sitelinks (Wikipedia-Sprachversionen u. a.) als Bekanntheitsfilter.
BASE = {
    'film': ('SELECT ?item ?sl WHERE { ?item wdt:P31 wd:Q11424; wikibase:sitelinks ?sl. FILTER(?sl >= {sl}) }', 25),
    'song': ('SELECT DISTINCT ?item ?sl WHERE { VALUES ?c { wd:Q134556 wd:Q7366 } ?item wdt:P31 ?c; '
             'wikibase:sitelinks ?sl. FILTER(?sl >= {sl}) }', 8),
    'city': ('SELECT DISTINCT ?item ?sl WHERE { VALUES ?c { wd:Q1549591 wd:Q5119 } ?item wdt:P31 ?c; '
             'wikibase:sitelinks ?sl. FILTER(?sl >= {sl}) }', 30),
    'colour': ('SELECT DISTINCT ?item ?sl WHERE { ?item wdt:P465 ?h; (wdt:P31|wdt:P279)/wdt:P279* wd:Q1075; '
               'wikibase:sitelinks ?sl. }', 0),
    'drink': ('SELECT DISTINCT ?item ?sl WHERE { ?item (wdt:P31|wdt:P279)/wdt:P279* wd:Q40050; wikibase:sitelinks ?sl. '
              'FILTER(?sl >= {sl}) FILTER NOT EXISTS { ?item wdt:P176 [] } FILTER NOT EXISTS { ?item wdt:P1716 [] } }', 3),
    # Marken und Firmen fallen erst in vektoren.py über ihre Oberklassen heraus (im SPARQL läuft das ins Zeitlimit).
    'scent': ('SELECT DISTINCT ?item ?sl ?c WHERE { VALUES ?c { wd:Q42527 wd:Q207123 wd:Q170885 wd:Q1364 wd:Q506 wd:Q3314483 wd:Q273131 } '
              '?item wdt:P31|wdt:P279|wdt:P366 ?c. ?item wikibase:sitelinks ?sl. FILTER(?sl >= {sl}) }', 5),
    'word': ('SELECT DISTINCT ?item ?sl ?c WHERE { VALUES ?c { wd:Q9415 wd:Q157811 wd:Q2393196 wd:Q194112 wd:Q205555 } '
             '?item wdt:P31|wdt:P279 ?c. ?item wikibase:sitelinks ?sl. FILTER(?sl >= {sl}) }', 3),
}
# Tiere: eine Abfrage je Großgruppe (Arten mit vielen Sitelinks). Alle Tiere auf einmal läuft ins Zeitlimit.
ANIMAL_GROUPS = {  # Name: (Q-ID, Mindest-Sitelinks, Gruppe für die Regeln in vektoren.py)
    'mammal': ('Q7377', 25, 'mammal'), 'bird': ('Q5113', 40, 'bird'),
    'squamata': ('Q122422', 25, 'reptile'), 'turtle': ('Q223044', 20, 'reptile'), 'crocodile': ('Q25363', 15, 'reptile'),
    'frog': ('Q53636', 20, 'amphibian'), 'salamander': ('Q53663', 15, 'amphibian'),
    'shark': ('Q7372', 20, 'shark'), 'butterfly': ('Q28319', 25, 'insect'), 'hymenoptera': ('Q22651', 20, 'insect'),
    'beetle': ('Q22671', 25, 'insect'), 'cephalopod': ('Q128257', 15, 'mollusc'),
}
ANIMAL_Q = ('SELECT ?item ?sl WHERE { ?item wdt:P171+ wd:{q}. ?item wdt:P105 ?rank; wikibase:sitelinks ?sl. '
            'VALUES ?rank { wd:Q7432 wd:Q68947 } FILTER(?sl >= {sl}) }')
# Haustiere sind Unterarten oder eigene Klassen; die nehmen wir ausdrücklich dazu.
ANIMAL_EXTRA = ['Q144', 'Q146', 'Q726', 'Q830', 'Q2934', 'Q7368', 'Q780', 'Q19707', 'Q7378']

DETAIL = {
    'film': '''SELECT ?item ?en ?de (GROUP_CONCAT(DISTINCT ?gl; separator="|") AS ?genres) (MIN(YEAR(?d)) AS ?year)
      (MAX(?dur) AS ?duration) WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P136 ?g. ?g rdfs:label ?gl FILTER(LANG(?gl) = "en") }
      OPTIONAL { ?item wdt:P577 ?d } OPTIONAL { ?item wdt:P2047 ?dur } } GROUP BY ?item ?en ?de''',
    'song': '''SELECT ?item ?en ?de (GROUP_CONCAT(DISTINCT ?gl; separator="|") AS ?genres) (MIN(YEAR(?d)) AS ?year)
      (SAMPLE(?pl) AS ?performer) (MAX(?dur) AS ?duration) WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P136 ?g. ?g rdfs:label ?gl FILTER(LANG(?gl) = "en") }
      OPTIONAL { ?item wdt:P175 ?p. ?p rdfs:label ?pl FILTER(LANG(?pl) = "en") }
      OPTIONAL { ?item wdt:P577 ?d } OPTIONAL { ?item wdt:P2047 ?dur } } GROUP BY ?item ?en ?de''',
    'city': '''SELECT ?item ?en ?de (MAX(?pop) AS ?population) (SAMPLE(?lat) AS ?lat) (SAMPLE(?cl) AS ?country)
      (MAX(?cap) AS ?capital) WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P1082 ?pop } OPTIONAL { ?item p:P625/psv:P625/wikibase:geoLatitude ?lat }
      OPTIONAL { ?item wdt:P17 ?c. ?c rdfs:label ?cl FILTER(LANG(?cl) = "en") }
      BIND(EXISTS { ?item wdt:P31 wd:Q5119 } AS ?cap) } GROUP BY ?item ?en ?de''',
    'colour': '''SELECT ?item ?en ?de (SAMPLE(?h) AS ?hex) WHERE { VALUES ?item { {ids} } ?item wdt:P465 ?h. ''' + LABELS + '''
      } GROUP BY ?item ?en ?de''',
    'drink': '''SELECT ?item ?en ?de (GROUP_CONCAT(DISTINCT ?pl; separator="|") AS ?parents) (MAX(?abv) AS ?alcohol)
      WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P31|wdt:P279 ?p. ?p rdfs:label ?pl FILTER(LANG(?pl) = "en") }
      OPTIONAL { ?item wdt:P2665 ?abv } } GROUP BY ?item ?en ?de''',
    'scent': '''SELECT ?item ?en ?de (GROUP_CONCAT(DISTINCT ?pl; separator="|") AS ?parents) WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P31|wdt:P279|wdt:P366 ?p. ?p rdfs:label ?pl FILTER(LANG(?pl) = "en") } } GROUP BY ?item ?en ?de''',
    'word': '''SELECT ?item ?en ?de (GROUP_CONCAT(DISTINCT ?pl; separator="|") AS ?parents) WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P31|wdt:P279 ?p. ?p rdfs:label ?pl FILTER(LANG(?pl) = "en") } } GROUP BY ?item ?en ?de''',
    'animal': '''SELECT ?item ?en ?de ?taxon (SAMPLE(?cen) AS ?common_en) (SAMPLE(?cde) AS ?common_de)
      WHERE { VALUES ?item { {ids} } ''' + LABELS + '''
      OPTIONAL { ?item wdt:P225 ?taxon }
      OPTIONAL { ?item wdt:P1843 ?cen FILTER(LANG(?cen) = "en") } OPTIONAL { ?item wdt:P1843 ?cde FILTER(LANG(?cde) = "de") }
      } GROUP BY ?item ?en ?de ?taxon''',
}


# Abstammung der Tiere: feste Kette aus neun Eltern-Schritten (Gattung … Ordnung/Klasse) statt P171*.
# Der Pfad-Operator lief bei 4000 Arten wiederholt ins Zeitlimit. Alle wissenschaftlichen Namen der Kette
# landen in "lineage"; die Regeln in vektoren.py suchen darin nach Familien und Ordnungen.
LINEAGE = '''SELECT ?item ?n1 ?n2 ?n3 ?n4 ?n5 ?n6 ?n7 ?n8 ?n9 WHERE { VALUES ?item { {ids} } ?item wdt:P171 ?a1.
  OPTIONAL { ?a1 wdt:P225 ?n1 } OPTIONAL { ?a1 wdt:P171 ?a2. OPTIONAL { ?a2 wdt:P225 ?n2 } OPTIONAL { ?a2 wdt:P171 ?a3. OPTIONAL { ?a3 wdt:P225 ?n3 }
  OPTIONAL { ?a3 wdt:P171 ?a4. OPTIONAL { ?a4 wdt:P225 ?n4 } OPTIONAL { ?a4 wdt:P171 ?a5. OPTIONAL { ?a5 wdt:P225 ?n5 } OPTIONAL { ?a5 wdt:P171 ?a6. OPTIONAL { ?a6 wdt:P225 ?n6 }
  OPTIONAL { ?a6 wdt:P171 ?a7. OPTIONAL { ?a7 wdt:P225 ?n7 } OPTIONAL { ?a7 wdt:P171 ?a8. OPTIONAL { ?a8 wdt:P225 ?n8 } OPTIONAL { ?a8 wdt:P171 ?a9. OPTIONAL { ?a9 wdt:P225 ?n9 }
  } } } } } } } } }'''


def query(sparql, tries=6):
    url = ENDPOINT + '?' + urllib.parse.urlencode({'query': sparql, 'format': 'json'})
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/sparql-results+json'})
            with urllib.request.urlopen(req, timeout=90) as r:
                rows = json.load(r)['results']['bindings']
            time.sleep(1.0)
            return [{k: v['value'] for k, v in row.items()} for row in rows]
        except Exception as e:  # 429/502/Timeout: warten und noch einmal
            wait = 5 + 10 * t
            print(f'  Wikidata: {e}; neuer Versuch in {wait} s')
            time.sleep(wait)
    raise SystemExit('Wikidata antwortet nicht; später noch einmal versuchen.')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def fetch(cat, log=print):
    """Alle Einträge einer Kategorie mit Details, als Liste von Dicts (nach Q-ID sortiert)."""
    base = {}
    cache = pathlib.Path(__file__).resolve().parents[2] / 'work' / 'katalog' / f'{cat}-basis.json'
    if cat == 'animal' and cache.exists():  # die Gruppenabfragen dauern lange: Zwischenstand wiederverwenden
        base = json.loads(cache.read_text())
        log(f'  animal: Basis aus {cache.name}')
    elif cat == 'animal':
        for name, (q, sl, group) in ANIMAL_GROUPS.items():
            try:
                rows = query(ANIMAL_Q.replace('{q}', q).replace('{sl}', str(sl)), tries=3)
            except SystemExit:
                log(f'  animal/{name}: Zeitlimit, übersprungen'); continue
            log(f'  animal/{name}: {len(rows)}')
            for r in rows:
                base.setdefault(qid(r['item']), {'sl': int(r['sl']), 'group': group})
        for q in ANIMAL_EXTRA:
            if q not in base:
                rows = query(f'SELECT ?sl WHERE {{ wd:{q} wikibase:sitelinks ?sl }}')
                base[q] = {'sl': int(rows[0]['sl']) if rows else 0, 'group': 'domestic'}
        cache.write_text(json.dumps(base))
    else:
        q, sl = BASE[cat]
        for r in query(q.replace('{sl}', str(sl))):
            e = base.setdefault(qid(r['item']), {'sl': int(r['sl'])})
            if 'c' in r: e.setdefault('classes', set()).add(qid(r['c']))
    log(f'  {cat}: {len(base)} Einträge, hole Details …')
    ids = sorted(base)
    out = []
    step = 50 if cat == 'animal' else 250
    teile = cache.parent / f'{cat}-teile'
    if cat == 'animal': teile.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(ids), step):
        chunk = ids[i:i + step]
        teil = teile / f'{i:05d}.json'
        if cat == 'animal' and teil.exists():  # Wiederaufnahme nach Abbruch
            out.extend(json.loads(teil.read_text())); continue
        rows = query(DETAIL[cat].replace('{ids}', ' '.join('wd:' + x for x in chunk)))
        seen, neu = set(), []
        for r in rows:
            q = qid(r['item'])
            if q in seen: continue  # mehrere Bezeichnungen: die erste genügt
            seen.add(q)
            e = {'id': q, **{k: v for k, v in base[q].items() if k != 'classes'}}
            if 'classes' in base[q]: e['classes'] = sorted(base[q]['classes'])
            for k, v in r.items():
                if k != 'item': e[k] = v
            neu.append(e)
        if cat == 'animal':
            lin = {}
            for j in range(0, len(chunk), 25):
                try:
                    for r in query(LINEAGE.replace('{ids}', ' '.join('wd:' + x for x in chunk[j:j + 25])), tries=4):
                        lin.setdefault(qid(r['item']), set()).update(v for k, v in r.items() if k != 'item')
                except SystemExit:
                    log(f'  animal: Abstammung für Block {i + j} nicht geholt, Regeln nur nach Gruppe')
            for e in neu:
                if e['id'] in lin: e['lineage'] = '|'.join(sorted(lin[e['id']]))
            teil.write_text(json.dumps(neu))
            if (i // step) % 10 == 0: log(f'  animal: {i + len(chunk)} von {len(ids)}')
        out.extend(neu)
    mul_labels(out, log)
    return sorted(out, key=lambda e: e['id'])


def mul_labels(entries, log=print):
    """Seit 2024 trägt Wikidata viele Namen nur noch als sprachübergreifendes Label ("mul") und löscht das
    gleichlautende englische. Wo en oder de fehlt, wird das mul-Label eingesetzt."""
    missing = [e for e in entries if not e.get('en') or not e.get('de')]
    found = 0
    for i in range(0, len(missing), 250):
        chunk = missing[i:i + 250]
        rows = query('SELECT ?item ?mul WHERE { VALUES ?item { ' + ' '.join('wd:' + e['id'] for e in chunk) +
                     ' } ?item rdfs:label ?mul FILTER(LANG(?mul) = "mul") }')
        mul = {qid(r['item']): r['mul'] for r in rows}
        for e in chunk:
            if e['id'] in mul:
                found += 1
                for lang in ('en', 'de'):
                    if not e.get(lang): e[lang] = mul[e['id']]
    log(f'  mul-Labels für {found} von {len(missing)} Einträgen ohne en/de')
