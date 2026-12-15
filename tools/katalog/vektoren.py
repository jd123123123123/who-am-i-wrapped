"""Merkmalsvektoren aus Metadaten, Archetypen per k-means, Ausgabe des eingefrorenen Katalogs.

Jede Kategorie hat fünf Merkmale (stable.CATEGORY_TRAITS). Ein Vektor ist 5 ganze Zahlen 1..5.
Quelle je Eintrag, in dieser Reihenfolge:
  1. eine eingefrorene LLM-Bewertung aus tools/katalog/llm/<kat>.json, falls vorhanden;
  2. sonst Regeln auf Wikidata-Metadaten (Genre, Taxonomie, Einwohner, Breitengrad, Farbwert …), unten je Kategorie.
Die Regeln sind grob mit Absicht: sie geben jedem Eintrag eine plausible Richtung, die Feinheit kommt aus der
LLM-Bewertung. Wie viele Einträge welche Quelle haben, steht im Manifest.
"""
import colorsys, json, math, pathlib, random, re, sys

import stable

T = stable.CATEGORY_TRAITS


def clamp5(x):
    return max(1, min(5, int(math.floor(x + 0.5))))


def apply(cat, rules, text):
    """rules: [(regex, {merkmal: gewicht})]; jede passende Regel zählt einmal. Ergebnis 3 + Summe, gerundet."""
    acc = {k: 0.0 for k in T[cat]}
    for rx, w in rules:
        if re.search(rx, text):
            for k, x in w.items():
                if k in acc: acc[k] += x  # Merkmale anderer Kategorien zählen nicht
    return acc


def vec(cat, acc, base=3.0):
    """Rohwerte (ungerundet). entries_for verteilt sie je Merkmal über die ganze Skala (quantile())."""
    return tuple(base + acc[k] for k in T[cat])


def quantile(raws):
    """Regel-Rohwerte je Merkmal auf 1..5 nach Rang (Fünftel der Kategorie, Gleichstände teilen sich den mittleren Rang).
    Ohne das hätten z. B. fast alle Filme 'wagemutig' >= 3, weil die Genre-Regeln meist nach oben schieben,
    und ein vorsichtiges Profil fände keinen vorsichtigen Film."""
    if not raws: return []
    n, dims = len(raws), len(raws[0])
    out = [[0] * dims for _ in raws]
    for d in range(dims):
        vals = sorted(r[d] for r in raws)
        first, last = {}, {}
        for i, v in enumerate(vals):
            first.setdefault(v, i); last[v] = i
        for j, r in enumerate(raws):
            mid = (first[r[d]] + last[r[d]]) / 2 + 0.5
            out[j][d] = min(5, 1 + int(5 * mid / n))
    return [''.join(map(str, o)) for o in out]


# ---------- Film: Genres (englische Wikidata-Bezeichnungen) ----------
FILM = [
    (r'science fiction|sci-fi|cyberpunk|space', {'neugier': 2}),
    (r'fantasy', {'neugier': 1.5, 'gefuehl': .5}),
    (r'documentary', {'neugier': 1.5, 'energie': -1, 'humor': -.5}),
    (r'drama', {'gefuehl': 1.5, 'humor': -1, 'energie': -.5}),
    (r'romance|romantic', {'gefuehl': 2, 'risiko': -.5}),
    (r'comedy', {'humor': 2}),
    (r'animat', {'humor': 1, 'gefuehl': .5}),
    (r'family|children', {'humor': 1, 'risiko': -1}),
    (r'musical|music', {'gefuehl': 1, 'energie': 1, 'humor': .5}),
    (r'action', {'energie': 2, 'risiko': 1.5}),
    (r'adventure', {'risiko': 1, 'neugier': 1, 'energie': 1}),
    (r'thriller|suspense', {'risiko': 1.5, 'energie': 1, 'humor': -1}),
    (r'horror|slasher|zombie', {'risiko': 2, 'energie': 1, 'humor': -1, 'gefuehl': -.5}),
    (r'\bwar\b', {'risiko': 1.5, 'humor': -1.5, 'gefuehl': .5}),
    (r'crime|gangster|heist|mafia', {'risiko': 1.5, 'gefuehl': -.5}),
    (r'mystery|detective', {'neugier': 1, 'gefuehl': -.5}),
    (r'biograph|historical|period|epic', {'neugier': .5, 'energie': -.5, 'humor': -.5}),
    (r'western', {'risiko': 1, 'neugier': -.5}),
    (r'superhero', {'energie': 1.5, 'risiko': 1, 'humor': .5}),
    (r'sport', {'energie': 1.5}),
    (r'psycholog', {'gefuehl': .5, 'neugier': .5, 'humor': -1}),
    (r'satir|black comedy|parody', {'humor': 1.5, 'neugier': .5, 'risiko': .5}),
    (r'teen|coming-of-age', {'gefuehl': 1, 'humor': .5}),
    (r'disaster', {'risiko': 1, 'energie': 1}),
    (r'spy|espionage', {'risiko': 1, 'energie': 1}),
    (r'noir', {'risiko': 1, 'gefuehl': -.5, 'energie': -.5}),
    (r'art film|independent|experimental|avant-garde', {'neugier': 1, 'energie': -1}),
    (r'martial arts', {'energie': 2, 'risiko': 1}),
]


def film(e):
    acc = apply('film', FILM, (e.get('genres') or '').lower())
    y = int(e['year']) if e.get('year', '').lstrip('-').isdigit() else None
    if y and y < 1970: acc['neugier'] -= .5; acc['energie'] -= .5
    try:
        if float(e.get('duration') or 0) > 150: acc['energie'] -= .5
    except ValueError: pass
    return vec('film', acc)


SONG = [
    (r'\brock\b|rock music|rock and roll', {'energie': 1}),
    (r'hard rock|heavy metal|metal|punk', {'energie': 2, 'tempo': 1.5, 'gefuehl': -.5}),
    (r'\bpop\b|pop music|pop rock|dance-pop|teen pop', {'gesellig': 1, 'humor': .5}),
    (r'dance|disco|house|techno|edm|electronic dance|eurodance|trance', {'energie': 2, 'tempo': 2, 'gesellig': 2, 'humor': 1}),
    (r'hip hop|rap|trap', {'energie': 1, 'tempo': 1, 'gefuehl': -.5}),
    (r'ballad|soul|blues|torch', {'gefuehl': 2, 'tempo': -1.5, 'energie': -1}),
    (r'folk|country|americana', {'gefuehl': 1, 'tempo': -.5, 'gesellig': .5}),
    (r'jazz|swing', {'gefuehl': .5, 'humor': .5}),
    (r'classical|opera|aria|symphon', {'energie': -1, 'gefuehl': 1, 'gesellig': -1}),
    (r'r&b|rhythm and blues|contemporary r', {'gefuehl': 1, 'gesellig': .5}),
    (r'reggae|ska', {'tempo': -1, 'humor': 1, 'gesellig': 1}),
    (r'indie|alternative', {'gesellig': -.5, 'gefuehl': .5}),
    (r'synth|new wave|electropop', {'energie': 1, 'tempo': 1}),
    (r'funk', {'energie': 1.5, 'humor': 1, 'gesellig': 1.5}),
    (r'schlager', {'gesellig': 2, 'humor': 1.5}),
    (r'ambient|chill|downtempo|lo-fi', {'energie': -2, 'tempo': -2}),
    (r'grunge|emo', {'energie': 1.5, 'gesellig': -1, 'humor': -1}),
    (r'christmas', {'gesellig': 1.5, 'gefuehl': 1}),
    (r'children|novelty|comedy', {'humor': 2}),
    (r'latin|reggaeton|salsa|samba|bossa', {'energie': 1.5, 'gesellig': 2, 'tempo': 1}),
    (r'gospel|spiritual', {'gefuehl': 1.5, 'gesellig': 1}),
    (r'k-pop|j-pop', {'energie': 1, 'gesellig': 1.5, 'humor': 1}),
]


def song(e):
    acc = apply('song', SONG, (e.get('genres') or '').lower())
    try:
        if float(e.get('duration') or 0) > 360: acc['tempo'] -= .5
    except ValueError: pass
    return vec('song', acc)


# ---------- Tier: Taxonomie (Ordnung/Familie, wissenschaftliche Namen) ----------
ANIMAL_GROUP = {
    'mammal': {'gesellig': .5}, 'bird': {'energie': 1, 'spontan': .5}, 'reptile': {'energie': -1.5, 'gesellig': -1.5, 'spontan': -1},
    'amphibian': {'humor': .5, 'energie': -.5, 'gesellig': -.5}, 'fish': {'gesellig': .5, 'humor': -.5},
    'shark': {'risiko': 2, 'energie': 1, 'gesellig': -1}, 'insect': {'energie': .5},
    'arachnid': {'gesellig': -2, 'risiko': 1, 'spontan': -1}, 'mollusc': {'energie': -1, 'gesellig': -1},
    'crustacean': {'humor': .5, 'risiko': .5}, 'cnidarian': {'energie': -1.5, 'spontan': 1}, 'echinoderm': {'energie': -2},
    'domestic': {'gesellig': 1.5, 'risiko': -1},
}
ANIMAL = [
    (r'\bprimates\b', {'gesellig': 1.5, 'humor': 1.5, 'spontan': 1}),
    (r'\bcarnivora\b', {'risiko': 1.5, 'energie': .5}),
    (r'\bfelidae\b', {'gesellig': -1.5, 'risiko': 1, 'spontan': .5}),
    (r'\bcanidae\b', {'gesellig': 1.5, 'energie': 1}),
    (r'\bursidae\b', {'gesellig': -1, 'energie': -.5, 'humor': .5}),
    (r'\bmustelidae\b', {'energie': 1, 'humor': 1.5, 'spontan': 1}),
    (r'\bphocidae\b|\botariidae\b|\bodobenidae\b', {'gesellig': 1.5, 'humor': 1}),
    (r'\bcetacea\b|\bdelphinidae\b', {'gesellig': 2, 'humor': 1, 'energie': .5}),
    (r'\brodentia\b', {'energie': 1.5, 'spontan': 1.5, 'humor': 1, 'risiko': -1}),
    (r'\blagomorpha\b', {'energie': 1, 'risiko': -1.5, 'spontan': 1}),
    (r'\bchiroptera\b', {'gesellig': 1.5, 'spontan': 1, 'energie': .5}),
    (r'\bartiodactyla\b', {'gesellig': 1.5, 'risiko': -1}),
    (r'\bperissodactyla\b', {'energie': 1, 'gesellig': 1}),
    (r'\bproboscidea\b', {'gesellig': 2, 'energie': -1, 'risiko': -1}),
    (r'\bdiprotodontia\b|\bdasyuromorphia\b', {'humor': 1, 'spontan': .5}),
    (r'\bpilosa\b|\bcingulata\b', {'energie': -2, 'humor': 1.5, 'risiko': -1}),
    (r'\baccipitriformes\b|\bfalconiformes\b', {'risiko': 1.5, 'gesellig': -1.5, 'energie': 1.5}),
    (r'\bstrigiformes\b', {'energie': -1.5, 'gesellig': -1.5, 'spontan': -1}),
    (r'\bpsittaciformes\b', {'gesellig': 2, 'humor': 2, 'spontan': 1}),
    (r'\bpasseriformes\b', {'energie': 1, 'spontan': 1, 'humor': .5}),
    (r'\bcorvidae\b', {'humor': 1, 'spontan': .5, 'risiko': .5}),
    (r'\banseriformes\b', {'gesellig': 1.5, 'humor': .5}),
    (r'\bsphenisciformes\b', {'gesellig': 2, 'humor': 1.5}),
    (r'\btrochilidae\b|\bapodiformes\b', {'energie': 2, 'spontan': 1.5}),
    (r'\bphoenicopteriformes\b', {'gesellig': 2, 'humor': 1}),
    (r'\bgruiformes\b|\bciconiiformes\b', {'gesellig': 1, 'energie': -.5}),
    (r'\btestudines\b', {'energie': -2, 'risiko': -1.5}),
    (r'\bcrocodilia\b', {'risiko': 1.5, 'energie': -1}),
    (r'\bserpentes\b', {'risiko': 1, 'gesellig': -1.5}),
    (r'\bhymenoptera\b', {'gesellig': 2, 'energie': 1.5, 'spontan': -1.5}),
    (r'\blepidoptera\b', {'spontan': 1.5, 'risiko': -1, 'humor': .5}),
    (r'\bcoleoptera\b', {'energie': -.5, 'spontan': -.5}),
    (r'\bodonata\b', {'energie': 1.5, 'spontan': .5}),
    (r'\bcephalopoda\b', {'spontan': 1.5, 'risiko': .5, 'gesellig': -1.5, 'humor': .5}),
    (r'\bselachimorpha\b|\blamniformes\b|\bcarcharhiniformes\b', {'risiko': 1}),
]


def animal(e):
    acc = {k: 0.0 for k in T['animal']}
    for k, x in ANIMAL_GROUP.get(e.get('group', ''), {}).items(): acc[k] += x
    for k, x in apply('animal', ANIMAL, (e.get('lineage') or '').lower()).items(): acc[k] += x
    return vec('animal', acc)


def city(e):
    try: pop = float(e.get('population') or 0)
    except ValueError: pop = 0
    try: lat = abs(float(e.get('lat') or 45))
    except ValueError: lat = 45
    sl = e.get('sl', 0)
    cap = e.get('capital') in ('true', True, '1')
    urban = 1 if pop < 2e5 else 2 if pop < 5e5 else 3 if pop < 1.5e6 else 4 if pop < 5e6 else 5
    warm = 5 if lat < 23 else 4 if lat < 35 else 3 if lat < 45 else 2 if lat < 55 else 1
    tempo = clamp5((urban + (4.5 if cap else 2.5)) / 2)
    social = clamp5(3 + (warm - 3) * .5 + (urban - 3) * .5)
    curious = 2 + (3 if sl >= 180 else 2 if sl >= 120 else 1 if sl >= 70 else 0)
    vals = {'urban': urban, 'gesellig': social, 'waerme': warm, 'tempo': tempo, 'neugier': curious}
    return ''.join(str(vals[k]) for k in T['city'])


def colour(e):
    h = (e.get('hex') or '').strip().lstrip('#')
    if not re.fullmatch(r'[0-9a-fA-F]{6}', h): return None
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    deg = hue * 360
    warmth = math.cos(math.radians(deg - 35))           # Orange = +1, Cyan/Blau = -1
    chroma = sat * (1 - abs(2 * light - 1))              # Buntheit 0..1
    vals = {
        'waerme': clamp5(3 + 2 * warmth * min(1, chroma * 2.5)),
        'energie': clamp5(1 + 4 * min(1, chroma * 1.6) * (0.6 + 0.4 * (light > .25))),
        'gefuehl': clamp5(3 + 1.6 * (0.55 - light) + 1.2 * (deg > 270 or deg < 20) * chroma),
        'humor': clamp5(1 + 4 * min(1, chroma * 1.3) * min(1, light * 1.6)),
        'risiko': clamp5(1.5 + 3 * chroma + (1 if light < .12 else 0)),
    }
    return ''.join(str(vals[k]) for k in T['colour'])


DRINK = [
    (r'coffee|espresso|caf', {'energie': 2, 'tempo': 1.5}),
    (r'\btea\b|tisane|infusion', {'energie': -.5, 'tempo': -1.5, 'waerme': 1}),
    (r'herbal tea|chamomile|rooibos', {'energie': -1.5}),
    (r'hot chocolate|cocoa|chocolate', {'waerme': 2, 'humor': 1}),
    (r'cocktail|mixed drink|punch', {'gesellig': 2, 'humor': 1.5}),
    (r'beer|ale|lager|stout|pilsner', {'gesellig': 2, 'humor': 1}),
    (r'\bwine\b', {'gesellig': 1, 'tempo': -1, 'waerme': .5}),
    (r'red wine', {'waerme': 1}),
    (r'sparkling|champagne|prosecco', {'humor': 1.5, 'gesellig': 1.5, 'energie': 1}),
    (r'whisk|brandy|cognac|rum|liqueur|spirit|vodka|gin|schnapps|distilled', {'tempo': -1, 'risiko': 0}),
    (r'juice|smoothie|lemonade', {'energie': 1, 'humor': .5}),
    (r'soft drink|soda|carbonated|cola', {'energie': 1, 'humor': 1.5}),
    (r'energy drink', {'energie': 2.5, 'tempo': 2}),
    (r'milk|shake|lassi|yogurt', {'waerme': 1, 'humor': 1.5}),
    (r'water', {'humor': -1}),
    (r'fermented|kombucha|kefir|kvass', {'humor': .5}),
    (r'hot drink|mulled|punch|toddy', {'waerme': 1.5, 'gesellig': .5}),
]


BRAND = re.compile(r'\b(brand|trademark|business|company|enterprise|brewery|winery|distillery|organization|manufacturer|product line)\b')


def drink(e):
    if BRAND.search((e.get('parents') or '').lower()): return None  # Marken und Firmen gehören nicht in den Katalog
    acc = apply('drink', DRINK, (e.get('parents') or '').lower() + ' ' + (e.get('en') or '').lower())
    try:
        if float(e.get('alcohol') or 0) > 20: acc['tempo'] -= .5
    except ValueError: pass
    return vec('drink', acc)


SCENT = [
    (r'spice', {'waerme': 1.5, 'energie': .5, 'neugier': 1}),
    (r'herb', {'urban': -1.5, 'energie': .5}),
    (r'flower|ornamental', {'gefuehl': 1.5, 'urban': -1, 'waerme': .5}),
    (r'citrus|lemon|lime|orange|grapefruit', {'energie': 2, 'waerme': -.5}),
    (r'essential oil|perfum', {'gefuehl': 1, 'urban': .5}),
    (r'incense|resin', {'gefuehl': 1, 'neugier': 1.5, 'energie': -1}),
    (r'fruit|berry', {'energie': 1, 'waerme': .5}),
    (r'wood|tree|conifer|pine|cedar', {'urban': -2, 'waerme': 1, 'energie': -1}),
    (r'mint|menthol', {'energie': 1.5, 'waerme': -1.5}),
]


def scent(e):
    return vec('scent', apply('scent', SCENT, (e.get('parents') or '').lower() + ' ' + (e.get('en') or '').lower()))


WORD = [
    (r'emotion|feeling', {'gefuehl': 1.5}),
    (r'virtue', {'risiko': -.5, 'spontan': -1}),
    (r'personality trait|character', {'neugier': .5}),
    (r'value', {'spontan': -1, 'gefuehl': .5}),
    (r'courage|brave|bold|adventure|daring', {'risiko': 2, 'energie': 1}),
    (r'joy|happiness|fun|play|humou?r', {'energie': 1, 'spontan': 1}),
    (r'calm|peace|patience|serenity|tranquil', {'energie': -2, 'risiko': -1}),
    (r'curiosity|wonder|interest', {'neugier': 2}),
    (r'love|compassion|empathy|kindness|gratitude', {'gefuehl': 1.5}),
    (r'discipline|diligence|prudence|order|temperance', {'spontan': -2, 'risiko': -1}),
]


def word(e):
    return vec('word', apply('word', WORD, (e.get('parents') or '').lower() + ' ' + (e.get('en') or '').lower()))


META = {'film': film, 'song': song, 'animal': animal, 'city': city, 'colour': colour, 'drink': drink, 'scent': scent, 'word': word}

LATIN = re.compile(r'^[A-Z][a-z]+ [a-z]+( [a-z]+)?$')


def label(e, lang):
    """Anzeigename: Bezeichnung in der Sprache, bei Tieren bevorzugt der Trivialname, nie der lateinische Name."""
    if 'common_' + lang in e and e['common_' + lang]: v = e['common_' + lang]
    else: v = e.get(lang) or ''
    if e.get('taxon') and v == e['taxon']: v = ''
    v = re.sub(r'\s*\((film|song|single|\d{4} film|[^)]*film)\)$', '', v).strip()
    return v


def prior(sl, threshold):
    """Bekanntheitsbonus 0..4: wie oft die Mindestzahl an Sitelinks überschritten wird (log2)."""
    if not sl or not threshold: return 0
    return max(0, min(4, int(math.log2(max(1, sl) / threshold))))


def entries_for(cat, roh, hand, llm):
    """[(id, de, en, vektor, bonus, extra, quelle)], ohne Einträge ohne brauchbaren Namen."""
    import wikidata
    out, seen = [], set()
    thresholds = {'film': 25, 'song': 8, 'city': 30, 'colour': 1, 'drink': 3, 'scent': 5, 'word': 3, 'animal': 25}
    if roh is not None:
        for e in roh['eintraege']:
            de, en = label(e, 'de'), label(e, 'en')
            if cat == 'animal' and not (de or en): continue
            if cat in ('animal', 'drink', 'scent', 'word') and not (de and en): continue  # Farben: ohne deutschen Namen gilt der englische (sonst blieben nur ~490)
            if not (de or en): continue
            if cat in ('animal',) and (LATIN.match(de or '') and LATIN.match(en or '')): continue
            if cat == 'scent' and de and en and LATIN.match(de) and not LATIN.match(en): de = ''  # „Ananas comosus“ → englischer Name
            de, en = de or en, en or de
            if cat == 'word' and (len(en) > 28 or len(de) > 28): continue
            if cat == 'song' and 'anthem' in (e.get('genres') or '').lower(): continue  # Hymnen sind kein Song über dich
            if cat == 'drink' and BRAND.search((e.get('parents') or '').lower()): continue
            key = (de.lower(), en.lower())
            if key in seen: continue
            v = llm.get(e['id']) or META[cat](e)
            if not v: continue
            seen.add(key)
            extra = ('#' + e['hex'].strip().lstrip('#').upper()) if cat == 'colour' else (e.get('performer') or '') if cat == 'song' else ''
            out.append((e['id'], de, en, v, prior(e.get('sl', 0), thresholds[cat]), extra, 'llm' if e['id'] in llm else 'metadaten', e.get('sl', 0)))
    for h in hand or []:
        if (h['de'].lower(), h['en'].lower()) in seen: continue
        v = llm.get(h['id'])
        if not v: continue  # Handlisten haben keine Metadaten: nur mit Bewertung
        seen.add((h['de'].lower(), h['en'].lower()))
        out.append((h['id'], h['de'], h['en'], v, 2, h.get('hex', ''), 'llm', 0))
    raw_idx = [i for i, e in enumerate(out) if isinstance(e[3], tuple)]
    for i, v in zip(raw_idx, quantile([out[i][3] for i in raw_idx])):
        out[i] = out[i][:3] + (v,) + out[i][4:]
    return out


def kmeans(points, weights, k, seed):
    """Deterministisches k-means (k-means++-Start mit festem Seed, 60 Runden). points: Listen ganzer Zahlen."""
    rnd = random.Random(seed)
    uniq = sorted(set(points))
    k = min(k, len(uniq))
    cnt = {}
    for p, w in zip(points, weights): cnt[p] = cnt.get(p, 0) + w
    cents = [list(uniq[rnd.randrange(len(uniq))])]
    while len(cents) < k:
        d = [min(sum((a - b) ** 2 for a, b in zip(p, c)) for c in cents) * cnt[p] for p in uniq]
        tot = sum(d)
        if tot == 0: break
        r, acc = rnd.random() * tot, 0
        for p, x in zip(uniq, d):
            acc += x
            if acc >= r: cents.append(list(p)); break
    for _ in range(60):
        groups = [[] for _ in cents]
        for p in uniq:
            j = min(range(len(cents)), key=lambda i: (sum((a - b) ** 2 for a, b in zip(p, cents[i])), i))
            groups[j].append(p)
        new = []
        for c, g in zip(cents, groups):
            if not g: new.append(c); continue
            w = sum(cnt[p] for p in g)
            new.append([sum(p[i] * cnt[p] for p in g) / w for i in range(len(c))])
        if new == cents: break
        cents = new
    return cents


def name_archetype(cat, c2, lang):
    traits = {t[0]: t for t in stable.TRAITS}
    dev = sorted(((abs(c - 6), -i, k, c) for i, (k, c) in enumerate(zip(T[cat], c2))), reverse=True)
    parts = []
    for d, _, k, c in dev[:2]:
        if d < 2: continue  # weniger als eine Stufe von der Mitte: kein prägendes Merkmal
        pole = traits[k][3] if c < 6 else traits[k][4]
        parts.append(pole[0 if lang == 'de' else 1])
    if not parts: return 'ausgeglichen' if lang == 'de' else 'balanced'
    return ' & '.join(parts)


K = {'film': 16, 'song': 16, 'animal': 16, 'city': 16, 'colour': 16, 'drink': 14, 'scent': 14, 'word': 16,
     'weather': 12, 'season': 8}


def build_category(cat, entries, version):
    pts = [tuple(int(c) for c in e[3]) for e in entries]
    cents = kmeans(pts, [1 + e[4] for e in entries], K[cat], seed=sum(map(ord, cat)))
    c2 = [[int(math.floor(2 * x + 0.5)) for x in c] for c in cents]
    # gleiche (gerundete) Zentren zusammenlegen, Reihenfolge fest
    uniq = []
    for c in c2:
        if c not in uniq: uniq.append(c)
    uniq.sort()
    arch = [{'id': f'{cat}-{i:02d}', 'c2': c, 'de': name_archetype(cat, c, 'de'), 'en': name_archetype(cat, c, 'en')}
            for i, c in enumerate(uniq)]
    # Einträge alphabetisch (englisch, dann ID): der Index ist der Tie-Break, in Python und JavaScript gleich
    # Reihenfolge = Gleichstandsregel: bekannter zuerst (mehr Sitelinks), dann alphabetisch, dann Q-ID
    entries = sorted(entries, key=lambda e: (-e[7], e[2].casefold(), e[0]))
    items = []
    for e in entries:
        p = [int(c) for c in e[3]]
        a = min(range(len(arch)), key=lambda i: (sum((2 * x - c) ** 2 for x, c in zip(p, arch[i]['c2'])), i))
        items.append([e[0], e[1], e[2], e[3], e[4], a] + ([e[5]] if e[5] else []))
    # leere Archetypen entfernen (kann nach dem Runden passieren), Indizes neu zählen
    used = sorted({it[5] for it in items})
    remap = {old: new for new, old in enumerate(used)}
    arch = [dict(arch[i], id=f'{cat}-{remap[i]:02d}') for i in used]
    for it in items: it[5] = remap[it[5]]
    for i, a in enumerate(arch):
        members = [it for it in items if it[5] == i]
        lead = max(members, key=lambda it: (it[4], -items.index(it)))
        a['leitbild'] = lead[0]; a['n'] = len(members)
    return {'kategorie': cat, 'version': version, 'merkmale': T[cat], 'archetypen': arch, 'eintraege': items}


def load_llm(llm_dir, cat):
    p = pathlib.Path(llm_dir) / f'{cat}.json'
    if not p.exists(): return {}
    d = json.loads(p.read_text(encoding='utf-8'))
    out = {}
    for k, v in d.get('bewertungen', d).items():
        if isinstance(v, dict): v = [v.get(t) for t in T[cat]]
        if isinstance(v, list) and len(v) == 5 and all(isinstance(x, int) and 1 <= x <= 5 for x in v):
            out[k] = ''.join(map(str, v))
    return out


def bauen(roh_dir, hand_dir, llm_dir, out_dir, version, gz_write):
    import hashlib, gzip
    hand_files = {'weather': 'wetter.json', 'season': 'jahreszeiten.json', 'scent': 'duefte.json', 'word': 'woerter.json'}
    manifest = {'version': version, 'kategorien': {}, 'merkmale': [
        {'key': k, 'de': de, 'en': en, 'pol1': {'de': p1[0], 'en': p1[1]}, 'pol5': {'de': p5[0], 'en': p5[1]}}
        for k, de, en, p1, p5 in stable.TRAITS],
        'quellen': {'wikidata': 'Wikidata (CC0 1.0), Abfragen in tools/katalog/wikidata.py',
                    'hand': 'Handlisten in tools/katalog/hand (MIT, Teil dieses Repos)',
                    'llm': 'eingefrorene LLM-Bewertungen in tools/katalog/llm (Modell und Datum in der Datei)'}}
    abgerufen = {}
    for cat in stable.CATEGORIES:
        rp = pathlib.Path(roh_dir) / f'{cat}.json.gz'
        roh = json.loads(gzip.decompress(rp.read_bytes())) if rp.exists() else None
        if roh: abgerufen[cat] = roh.get('abgerufen')
        hp = pathlib.Path(hand_dir) / hand_files.get(cat, '-')
        hand = json.loads(hp.read_text(encoding='utf-8')) if hp.exists() else []
        llm = load_llm(llm_dir, cat)
        entries = entries_for(cat, roh, hand, llm)
        if not entries:
            print(f'{cat}: keine Einträge, übersprungen'); continue
        data = build_category(cat, entries, version)
        raw = gz_write(pathlib.Path(out_dir) / f'{cat}.json.gz', data)
        src = {}
        for e in entries: src[e[6]] = src.get(e[6], 0) + 1
        manifest['kategorien'][cat] = {'datei': f'{cat}.json.gz', 'sha256': hashlib.sha256(raw).hexdigest(),
                                       'eintraege': len(data['eintraege']), 'archetypen': len(data['archetypen']),
                                       'bytes': len(raw), 'vektorquelle': src, 'wikidata_abgerufen': abgerufen.get(cat)}
        print(f'{cat}: {len(data["eintraege"])} Einträge, {len(data["archetypen"])} Archetypen, {len(raw) // 1024} KB, Quellen {src}')
    h = hashlib.sha256(json.dumps(manifest['kategorien'], sort_keys=True).encode()).hexdigest()[:8]
    manifest['kennung'] = f'{version}-{h}'
    (pathlib.Path(out_dir) / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    print('Katalog', manifest['kennung'])


RUBRIC = '''Score each item on five traits from 1 to 5 for a personality-matching poster ("Which {cat} am I?").
Traits for this category, in this order: {traits}.
Scale for each trait: 1 = {lows}; 5 = {highs}; 3 = neither.
Judge the item's typical image and mood, as a general audience perceives it. Answer only JSON:
{{"<id>": [n, n, n, n, n], ...}} with every id from the input.'''


def llm_export(roh_dir, hand_dir, out_dir, sample=300):
    """Pro Kategorie die bekanntesten `sample` Wikidata-Einträge plus alle Handlisten-Einträge."""
    import gzip
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    traits = {t[0]: t for t in stable.TRAITS}
    hand_files = {'weather': 'wetter.json', 'season': 'jahreszeiten.json', 'scent': 'duefte.json', 'word': 'woerter.json'}
    for cat in stable.CATEGORIES:
        items = []
        rp = pathlib.Path(roh_dir) / f'{cat}.json.gz'
        if rp.exists():
            roh = json.loads(gzip.decompress(rp.read_bytes()))['eintraege']
            roh = [e for e in roh if label(e, 'en') or label(e, 'de')]
            roh.sort(key=lambda e: (-e.get('sl', 0), e['id']))
            for e in (roh if sample is None else roh[:sample]):
                hint = e.get('performer') or e.get('year') or e.get('country') or ''
                items.append({'id': e['id'], 'name': label(e, 'en') or label(e, 'de'), 'hinweis': str(hint)})
        hp = pathlib.Path(hand_dir) / hand_files.get(cat, '-')
        if hp.exists():
            for h in json.loads(hp.read_text(encoding='utf-8')):
                items.append({'id': h['id'], 'name': h['en'], 'de': h['de']})
        if not items: continue
        prompt = RUBRIC.format(cat=cat, traits=', '.join(traits[k][2] for k in T[cat]),
                               lows=', '.join(f'{traits[k][2]}: {traits[k][3][1]}' for k in T[cat]),
                               highs=', '.join(f'{traits[k][2]}: {traits[k][4][1]}' for k in T[cat]))
        (out_dir / f'{cat}.json').write_text(json.dumps({'kategorie': cat, 'merkmale': T[cat], 'anleitung': prompt,
                                                          'eintraege': items}, ensure_ascii=False, indent=0), encoding='utf-8')
        print(f'{cat}: {len(items)} zum Bewerten')


def llm_run(in_dir, llm_dir, model='claude-haiku-4-5', batch=100):
    """Bewertet alle Dateien in llm-in über die Anthropic Messages API (temperature 0) und friert das Ergebnis
    in tools/katalog/llm/<kat>.json ein. Braucht ANTHROPIC_API_KEY. Bereits bewertete IDs werden übersprungen."""
    import os, urllib.request, time
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key: raise SystemExit('ANTHROPIC_API_KEY fehlt. Ohne Schlüssel: Bewertungen von Hand oder per Agent in tools/katalog/llm/ ablegen.')
    llm_dir = pathlib.Path(llm_dir); llm_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted(pathlib.Path(in_dir).glob('*.json')):
        job = json.loads(f.read_text(encoding='utf-8'))
        cat = job['kategorie']; outp = llm_dir / f'{cat}.json'
        done = json.loads(outp.read_text(encoding='utf-8')) if outp.exists() else {'modell': model, 'bewertungen': {}}
        todo = [e for e in job['eintraege'] if e['id'] not in done['bewertungen']]
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            body = {'model': model, 'max_tokens': 4000, 'temperature': 0,
                    'messages': [{'role': 'user', 'content': job['anleitung'] + '\n\nItems:\n' + json.dumps(chunk, ensure_ascii=False)}]}
            req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=json.dumps(body).encode(),
                                         headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            txt = json.load(urllib.request.urlopen(req, timeout=120))['content'][0]['text']
            import answers
            got = answers.extract_json(txt) or {}
            for k, v in got.items():
                if k in {e['id'] for e in chunk} and isinstance(v, list) and len(v) == 5:
                    done['bewertungen'][k] = [max(1, min(5, int(x))) for x in v]
            done['datum'] = time.strftime('%Y-%m-%d')
            outp.write_text(json.dumps(done, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
            print(f'{cat}: {len(done["bewertungen"])} bewertet')
