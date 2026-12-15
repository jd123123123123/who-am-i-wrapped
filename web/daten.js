/* Kopie von src/daten.js (tools/build.py). Nicht hier ändern. */
/* Daten: KI-Antworten tolerant lesen (wie answers.py) und Stabil-Modus (wie stable.py).
   Beide Python-Dateien und diese hier werden mit denselben Fällen getestet (tests/test_parity.py). */
(function (root) {
  'use strict';
  const KEYS = ['film', 'animal', 'weather', 'colour', 'scent', 'city', 'song', 'season', 'drink', 'word'];
  const DE_KEYS = { film: 'film', animal: 'tier', weather: 'wetter', colour: 'farbe', scent: 'duft', city: 'stadt', song: 'song', season: 'jahreszeit', drink: 'getraenk', word: 'wort' };
  const CAT_ALIAS = {
    film: 'film', movie: 'film', filme: 'film', animal: 'animal', tier: 'animal', weather: 'weather', wetter: 'weather',
    colour: 'colour', color: 'colour', farbe: 'colour', scent: 'scent', smell: 'scent', fragrance: 'scent', duft: 'scent', geruch: 'scent',
    city: 'city', stadt: 'city', song: 'song', lied: 'song', track: 'song', season: 'season', jahreszeit: 'season',
    drink: 'drink', beverage: 'drink', getraenk: 'drink', word: 'word', wort: 'word', word_of_the_year: 'word', wort_des_jahres: 'word', jahreswort: 'word',
  };
  const FIELD_ALIAS = {
    answer: ['antworten', 'answers', 'antwort', 'answer'],
    reason: ['gruende', 'reasons', 'grund', 'reason', 'begruendungen', 'begruendung', 'warum', 'why'],
    explanation: ['erklaerungen', 'explanations', 'erklaerung', 'explanation', 'details'],
    moment: ['momente', 'moments', 'moment', 'zitate', 'quotes', 'zitat', 'quote', 'erinnerung', 'memory', 'beleg', 'evidence'],
  };
  const TARGET = { answer: 'answers', reason: 'reasons', explanation: 'explanations', moment: 'moments' };
  const KI_KEYS = ['ki', 'assistant', 'ai', 'model', 'modell', 'quelle', 'source'];
  const MAX_QUOTE_WORDS = 20;
  const SENSITIVE = new RegExp('(krank|diagnos|therap|depress|angststör|panikattack|medikament|tablette|arzt|ärzt|klinik|krankenhaus|schwanger|' +
    'gehalt|schulden|kredit|miete|kontostand|pleite|insolven|steuer|€|\\$|euro\\b|' +
    'trennung|scheidung|affäre|freundin|freund\\b|ehefrau|ehemann|ex-|\\bex\\b|dating|sex|' +
    'adresse|straße|strasse|wohne in|hausnummer|passwort|\\bpin\\b|iban|telefonnummer|handynummer|' +
    'vertraulich|nda\\b|\\bkund(e|in)|chef|chefin|kündig|abmahnung|' +
    'illness|diagnos|therapy|therapist|depress|anxiety|medication|doctor|hospital|pregnan|' +
    'salary|debt|loan|\\brent\\b|bank account|broke\\b|divorce|breakup|girlfriend|boyfriend|wife|husband|' +
    'address|street|password|phone number|confidential|client|my boss|boss\\b|fired\\b|lawsuit|religi|kirche|church|moschee|mosque|politi|partei\\b|wahlkampf|\\belection)', 'gi');

  function slug(k) {
    let s = String(k).replace(/[äÄ]/g, 'ae').replace(/[öÖ]/g, 'oe').replace(/[üÜ]/g, 'ue').replace(/ß/g, 'ss').toLowerCase();
    s = s.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
    return s.replace(/_(19|20)\d\d$/, '');
  }
  function kandidaten(t) {
    const out = []; let tiefe = 0, start = -1, inStr = false, esc = false;
    for (let i = 0; i < t.length; i++) {
      const ch = t[i];
      if (inStr) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inStr = false; continue; }
      if (ch === '"') inStr = true;
      else if (ch === '{') { if (tiefe === 0) start = i; tiefe++; }
      else if (ch === '}' && tiefe) { tiefe--; if (tiefe === 0) out.push(t.slice(start, i + 1)); }
    }
    return out;
  }
  function laden(s) {
    const fixes = [x => x, x => x.replace(/,\s*([}\]])/g, '$1'), x => x.replace(/[“”„]/g, '"').replace(/,\s*([}\]])/g, '$1')];
    for (const f of fixes) { try { return JSON.parse(f(s)); } catch (e) { /* nächster Versuch */ } }
    return null;
  }
  function istObjekt(v) { return v && typeof v === 'object' && !Array.isArray(v); }
  function extractJson(text) {
    if (istObjekt(text)) return text;
    if (typeof text !== 'string') return null;
    let t = text.replace(/^﻿/, '').trim().replace(/```[a-zA-Z]*\s*/g, '');
    const ganz = laden(t);
    if (istObjekt(ganz)) return ganz;
    let best = null;
    for (const c of kandidaten(t)) { const v = laden(c); if (istObjekt(v) && (!best || c.length > best[0])) best = [c.length, v]; }
    return best ? best[1] : null;
  }
  // alle lesbaren JSON-Objekte im Text (für mehrere Profil-Läufe untereinander)
  function alleJson(t) {
    if (typeof t !== 'string') return istObjekt(t) ? [t] : [];
    t = t.replace(/^\uFEFF/, '').replace(/```[a-zA-Z]*\s*/g, '');
    return kandidaten(t).map(laden).filter(istObjekt);
  }
  function text(v) {
    if (v == null) return '';
    if (Array.isArray(v)) v = v.map(String).join(' ');
    return String(v).replace(/\s+/g, ' ').trim();
  }
  const cat = k => CAT_ALIAS[slug(k)] || null;
  const feld = k => { const s = slug(k); for (const f in FIELD_ALIAS) if (FIELD_ALIAS[f].includes(s)) return f; return null; };
  const DE_WERTE = Object.values(DE_KEYS).filter(k => k !== 'film' && k !== 'song');

  function parse(obj) {
    const data = istObjekt(obj) ? obj : extractJson(obj);
    const out = { answers: {}, reasons: {}, explanations: {}, moments: {}, ki: '', handle: '', year: null, lang: null, quotes: true, example: false };
    if (!istObjekt(data)) { out.lang = 'en'; return out; }
    let deutsch = false;
    const take = (c, value) => {
      if (istObjekt(value)) { for (const k of Object.keys(value)) { const f = feld(k); if (f && text(value[k])) out[TARGET[f]][c] = text(value[k]); } }
      else if (text(value)) out.answers[c] = text(value);
    };
    const items = data.items || data.eintraege || data.antwortliste;
    if (Array.isArray(items)) for (const it of items) if (istObjekt(it)) {
      const name = it.kategorie || it.category || it.frage || '', c = cat(name);
      if (DE_WERTE.includes(slug(name)) || 'kategorie' in it) deutsch = true;
      if (c) take(c, it);
    }
    for (const k of Object.keys(data)) {
      const v = data[k], c = cat(k), f = feld(k), s = slug(k);
      if (DE_WERTE.includes(s)) deutsch = true;
      if (c) take(c, v);
      else if (f && istObjekt(v)) {
        if (['antworten', 'gruende', 'erklaerungen', 'momente', 'zitate'].includes(s)) deutsch = true;
        for (const kk of Object.keys(v)) {
          const cc = cat(kk); if (!cc) continue;
          if (f === 'answer') take(cc, v[kk]); else if (text(v[kk])) out[TARGET[f]][cc] = text(v[kk]);
          if (DE_WERTE.includes(slug(kk))) deutsch = true;
        }
      }
      else if (KI_KEYS.includes(s) && typeof v === 'string') out.ki = text(v);
      else if (['handle', 'instagram', 'name_tag'].includes(s)) out.handle = text(v);
      else if (s === 'year' || s === 'jahr') { const n = parseInt(v, 10); if (!isNaN(n)) out.year = n; }
      else if (['lang', 'sprache', 'language'].includes(s) && ['de', 'en'].includes(String(v).toLowerCase().slice(0, 2))) out.lang = String(v).toLowerCase().slice(0, 2);
      else if (['beispiel', 'example', 'fiktiv', 'fictional'].includes(s)) out.example = !!v;
      else if (s === 'zitate_weglassen' || s === 'no_quotes') out.quotes = !v;
      else if (['zitate_zeigen', 'quotes_on', 'show_quotes'].includes(s)) out.quotes = !!v;
    }
    if (out.lang == null) out.lang = deutsch ? 'de' : 'en';
    for (const k of ['farbeHex', 'farbe_hex', 'colour_hex']) if (typeof data[k] === 'string' && /^#[0-9a-fA-F]{6}$/.test(data[k])) out.colour_hex = data[k].toUpperCase();
    for (const k of ['modus', 'katalog', 'archetypen']) if (data[k]) out[k] = data[k];
    return out;
  }
  function shorten(t, n) {
    n = n || MAX_QUOTE_WORDS; const w = text(t).split(' ').filter(Boolean);
    if (w.length <= n) return w.join(' ');
    return w.slice(0, n).join(' ').replace(/[,;:.–-]+$/, '') + ' …';
  }
  function sensitive(t) {
    const s = new Set(); String(t || '').replace(SENSITIVE, m => { s.add(m.toLowerCase()); return m; });
    return Array.from(s).sort();
  }

  // ---------------- Stabil-Modus ----------------
  const TRAITS = [
    ['neugier', 'Neugier', 'Curiosity', ['beständig', 'steady'], ['neugierig', 'curious']],
    ['tempo', 'Tempo', 'Pace', ['gemächlich', 'unhurried'], ['schnell', 'fast']],
    ['energie', 'Ruhe ↔ Energie', 'Calm ↔ Energy', ['ruhig', 'calm'], ['energiegeladen', 'energetic']],
    ['gefuehl', 'Kopf ↔ Gefühl', 'Head ↔ Heart', ['rational', 'rational'], ['gefühlvoll', 'emotional']],
    ['gesellig', 'Allein ↔ Gesellig', 'Solitary ↔ Social', ['eigenständig', 'independent'], ['gesellig', 'social']],
    ['risiko', 'Risiko', 'Risk', ['vorsichtig', 'careful'], ['wagemutig', 'bold']],
    ['waerme', 'Ästhetik kühl ↔ warm', 'Aesthetic cool ↔ warm', ['kühl', 'cool'], ['warm', 'warm']],
    ['spontan', 'Struktur ↔ Spontan', 'Structure ↔ Spontaneity', ['strukturiert', 'structured'], ['spontan', 'spontaneous']],
    ['urban', 'Natur ↔ Stadt', 'Nature ↔ City', ['naturverbunden', 'outdoorsy'], ['urban', 'urban']],
    ['humor', 'Ernst ↔ Verspielt', 'Serious ↔ Playful', ['ernst', 'serious'], ['verspielt', 'playful']],
  ];
  const TRAIT_KEYS = TRAITS.map(t => t[0]);
  const TRAIT_ALIAS = {
    curiosity: 'neugier', pace: 'tempo', speed: 'tempo', energy: 'energie', ruhe_energie: 'energie',
    emotion: 'gefuehl', head_heart: 'gefuehl', kopf_gefuehl: 'gefuehl', feeling: 'gefuehl',
    social: 'gesellig', sociability: 'gesellig', risk: 'risiko', warmth: 'waerme',
    aesthetic: 'waerme', aesthetik: 'waerme', spontaneity: 'spontan', struktur: 'spontan',
    structure: 'spontan', nature_city: 'urban', natur_stadt: 'urban', city: 'urban', stadt: 'urban',
    playfulness: 'humor', playful: 'humor', verspielt: 'humor', ernst: 'humor',
  };
  const CATEGORY_TRAITS = {
    film: ['neugier', 'gefuehl', 'risiko', 'humor', 'energie'], animal: ['gesellig', 'energie', 'risiko', 'spontan', 'humor'],
    weather: ['energie', 'waerme', 'tempo', 'gefuehl', 'spontan'], colour: ['waerme', 'energie', 'gefuehl', 'humor', 'risiko'],
    scent: ['waerme', 'gefuehl', 'urban', 'energie', 'neugier'], city: ['urban', 'gesellig', 'waerme', 'tempo', 'neugier'],
    song: ['energie', 'gefuehl', 'tempo', 'humor', 'gesellig'], season: ['waerme', 'energie', 'gesellig', 'gefuehl', 'neugier'],
    drink: ['energie', 'tempo', 'waerme', 'gesellig', 'humor'], word: ['neugier', 'risiko', 'energie', 'spontan', 'gefuehl'],
  };
  const CATEGORIES = Object.keys(CATEGORY_TRAITS);
  const CATEGORY_NAMES = {
    de: { film: 'Film', animal: 'Tier', weather: 'Wetter', colour: 'Farbe', scent: 'Duft', city: 'Stadt', song: 'Song', season: 'Jahreszeit', drink: 'Getränk', word: 'Wort' },
    en: { film: 'Film', animal: 'Animal', weather: 'Weather', colour: 'Colour', scent: 'Scent', city: 'City', song: 'Song', season: 'Season', drink: 'Drink', word: 'Word' },
  };
  const DIST_WEIGHT = 2, HYST_ARCHETYPE = 8, HYST_ITEM = 4;

  // Python: int(round(float(x))) rundet halbe Werte zur geraden Zahl; hier genauso.
  function rundeWiePython(x) {
    const f = Math.floor(x), d = x - f;
    if (d > 0.5) return f + 1; if (d < 0.5) return f;
    return f % 2 === 0 ? f : f + 1;
  }
  function clamp(v) {
    const x = parseFloat(String(v).replace(',', '.'));
    if (!isFinite(x)) return null;
    return Math.max(1, Math.min(5, rundeWiePython(x)));
  }
  function parseProfile(obj) {
    if (typeof obj === 'string') obj = extractJson(obj);
    if (!istObjekt(obj)) return {};
    let src = obj;
    for (const k of ['profil', 'profile', 'merkmale', 'traits']) if (istObjekt(obj[k])) { src = obj[k]; break; }
    const out = {};
    for (const k of Object.keys(src)) {
      let key = slug(k); key = TRAIT_ALIAS[key] || key;
      if (!TRAIT_KEYS.includes(key)) continue;
      let v = src[k], beleg = '';
      if (istObjekt(v)) {
        for (const x of ['beleg', 'evidence', 'begruendung', 'reason', 'grund']) if (v[x]) { beleg = String(v[x]).trim(); break; }
        let w; for (const x of ['wert', 'score', 'value', 'punkte', 'zahl']) if (x in v) { w = v[x]; break; }
        v = w;
      }
      if (v == null) continue;
      const w = clamp(v);
      if (w != null) out[key] = { wert: w, beleg };
    }
    return out;
  }
  function medianProfile(profiles) {
    const out = {};
    for (const k of TRAIT_KEYS) {
      const vals = profiles.filter(p => p[k]).map(p => [p[k].wert, p[k].beleg || '']);
      if (!vals.length) continue;
      const s = vals.map(v => v[0]).sort((a, b) => a - b), m = s[Math.floor((s.length - 1) / 2)];
      out[k] = { wert: m, beleg: vals.find(v => v[0] === m)[1] };
      if (vals.length > 1) out[k].laeufe = vals.map(v => v[0]);
    }
    return out;
  }
  function values(profile) { const o = {}; for (const k of TRAIT_KEYS) o[k] = profile && profile[k] ? profile[k].wert : 3; return o; }

  function match(c, vals, prev) {
    const p = c.merkmale.map(k => vals[k]);
    let bestA = 0, bestD = null; const ad = [];
    c.archetypen.forEach((a, i) => {
      let d = 0; for (let j = 0; j < p.length; j++) { const x = 2 * p[j] - a.c2[j]; d += x * x; }
      ad.push(d); if (bestD === null || d < bestD) { bestA = i; bestD = d; }
    });
    if (prev) { const pi = c.archetypen.findIndex(a => a.id === prev.archetyp); if (pi >= 0 && ad[pi] <= bestD + HYST_ARCHETYPE) bestA = pi; }
    let bestI = null, bestS = null; const scores = {};
    const E = c.eintraege;
    for (let i = 0; i < E.length; i++) {
      const e = E[i]; if (e[5] !== bestA) continue;
      let d = 0; for (let j = 0; j < p.length; j++) { const x = p[j] - (e[3].charCodeAt(j) - 48); d += x * x; }
      const s = DIST_WEIGHT * d - e[4]; scores[e[0]] = s;
      if (bestS === null || s < bestS) { bestI = i; bestS = s; }
    }
    if (prev && prev.id in scores && scores[prev.id] <= bestS + HYST_ITEM) bestI = E.findIndex(e => e[0] === prev.id);
    return [bestA, bestI];
  }
  function result(katalog, vals, lang, prev) {
    lang = lang || 'de'; const out = {};
    for (const cat of CATEGORIES) {
      const c = katalog.kategorien[cat]; if (!c) continue;
      const [a, i] = match(c, vals, (prev || {})[cat]);
      const e = c.eintraege[i], arch = c.archetypen[a];
      out[cat] = { id: e[0], name: lang === 'de' ? e[1] : e[2], de: e[1], en: e[2], archetyp: arch.id, archetyp_name: arch[lang === 'de' ? 'de' : 'en'] };
      if (e.length > 6 && e[6]) out[cat].extra = e[6];
    }
    return out;
  }
  function diff(katalog, alt, neu, altErgebnis, lang) {
    lang = lang || 'de';
    const neuErgebnis = result(katalog, neu, lang, altErgebnis), namen = CATEGORY_NAMES[lang], zeilen = [];
    for (const t of TRAITS) {
      const k = t[0]; if (alt[k] === neu[k]) continue;
      const betroffen = CATEGORIES.filter(c => CATEGORY_TRAITS[c].includes(k) && neuErgebnis[c] && altErgebnis[c] && neuErgebnis[c].id !== altErgebnis[c].id);
      const lab = lang === 'de' ? t[1] : t[2], hoch = neu[k] > alt[k];
      let s = lang === 'de' ? `${lab} ist von ${alt[k]} auf ${neu[k]} ${hoch ? 'gestiegen' : 'gesunken'}` : `${lab} ${hoch ? 'went up' : 'went down'} from ${alt[k]} to ${neu[k]}`;
      if (betroffen.length) s += ' → ' + betroffen.map(c => lang === 'de' ? `${namen[c]} wechselt von ${altErgebnis[c].name} zu ${neuErgebnis[c].name}` : `${namen[c]} changes from ${altErgebnis[c].name} to ${neuErgebnis[c].name}`).join('; ');
      zeilen.push(s + '.');
    }
    return zeilen;
  }

  root.WerBinIchDaten = { KEYS, DE_KEYS, CATEGORY_NAMES, MAX_QUOTE_WORDS, slug, kategorie: cat, extractJson, alleJson, parse, shorten, sensitive,
    TRAITS, TRAIT_KEYS, CATEGORY_TRAITS, CATEGORIES, parseProfile, medianProfile, values, match, result, diff };
})(typeof window !== 'undefined' ? window : globalThis);
