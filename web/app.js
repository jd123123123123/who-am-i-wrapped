/* „Ein Prompt, ein Link“: die KI schickt einen Link mit allen Antworten im Hash (#…). Der Hash wird nie an
   einen Server geschickt (Browser senden ihn nicht mit), die Seite rendert die Poster lokal.
   Nutzerwerte landen nur per textContent oder auf dem Canvas im DOM, nie per innerHTML. */
(function () {
  'use strict';
  const D = window.WerBinIchDaten, P = window.WrappedPoster;
  const CFG = window.WER_BIN_ICH_CONFIG || {};
  const $ = id => document.getElementById(id);

  // ---------- Link-Format v1 ----------
  // #v=1&ki=Claude&l=de&fi=Interstellar&ti=Wolf&…&gfi=Grund…&p=4342253432&ende=1
  // fi…wo = Antworten, g+Kürzel = Grund, p = Profil (Stabil, 10 Ziffern), ende=1 = Link ist vollständig.
  // Links, die die Seite selbst baut, tragen zusätzlich c = FNV-1a (32 bit, hex) über alles vor &c=.
  // (Eine KI kann keine Prüfsumme zuverlässig rechnen; für ihre Links prüft die Seite das Ende-Zeichen.)
  const KURZ = { fi: 'film', ti: 'tier', we: 'wetter', fa: 'farbe', du: 'duft', st: 'stadt', so: 'song', ja: 'jahreszeit', ge: 'getraenk', wo: 'wort' };
  const LANG = Object.fromEntries(Object.entries(KURZ).map(([k, v]) => [v, k]));
  const FELDER = Object.values(KURZ);
  const KANON = { film: 'film', tier: 'animal', wetter: 'weather', farbe: 'colour', duft: 'scent', stadt: 'city', song: 'song', jahreszeit: 'season', getraenk: 'drink', wort: 'word' };
  const ZU_FELD = Object.fromEntries(Object.entries(KANON).map(([k, v]) => [v, k]));
  const MAX_WERT = 300;

  function fnv(s) {
    let h = 0x811c9dc5;
    const b = new TextEncoder().encode(s);
    for (const x of b) { h ^= x; h = Math.imul(h, 0x01000193) >>> 0; }
    return h.toString(16).padStart(8, '0');
  }
  function dekodiere(v) {
    const s = String(v).replace(/\+/g, ' ');
    try { return decodeURIComponent(s); } catch (e) { return s.replace(/%[0-9a-fA-F]{2}/g, m => { try { return decodeURIComponent(m); } catch (x) { return ''; } }); }
  }
  // Liefert null (kein Link), {fehler} oder {daten}
  function liesLink(hash) {
    let h = String(hash || '').trim();
    const i = h.indexOf('#'); if (i >= 0) h = h.slice(i + 1);
    if (!h) return null;
    const teile = h.split('&'), m = {};
    for (const t of teile) { const j = t.indexOf('='); const k = (j < 0 ? t : t.slice(0, j)).trim().toLowerCase(); if (k && !(k in m)) m[k] = j < 0 ? '' : t.slice(j + 1); }
    if (m.vs === '1') return liesVergleich(m);
    if (!('v' in m)) return null;
    if (m.v !== '1') return { fehler: 'version' };
    if (!('ende' in m)) return { fehler: 'abgeschnitten' };
    if ('c' in m) {
      const vor = h.slice(0, h.indexOf('&c='));
      if (fnv(vor) !== m.c.toLowerCase()) return { fehler: 'pruefsumme' };
    }
    const w = k => k in m ? dekodiere(m[k]).trim().slice(0, MAX_WERT) : '';
    const daten = { antworten: {}, gruende: {}, ki: w('ki').slice(0, 40), lang: w('l') === 'en' ? 'en' : 'de', handle: w('h').slice(0, 40) };
    for (const [k, f] of Object.entries(KURZ)) { if (w(k)) daten.antworten[f] = w(k); if (w('g' + k)) daten.gruende[f] = w('g' + k); }
    const p = w('p').replace(/\D/g, '');
    if (p.length === 10 && /^[1-5]{10}$/.test(p)) daten.profil = p;
    else if (p) return { fehler: 'profil' };
    if (!daten.profil && !Object.keys(daten.antworten).length) return { fehler: 'leer' };
    return { daten };
  }
  function baueLink(daten, basis) {
    const e = encodeURIComponent, t = ['v=1'];
    if (daten.ki) t.push('ki=' + e(daten.ki));
    t.push('l=' + (daten.lang === 'en' ? 'en' : 'de'));
    if (daten.handle) t.push('h=' + e(daten.handle));
    if (daten.profil) t.push('p=' + daten.profil);
    for (const f of FELDER) if (daten.antworten[f]) t.push(LANG[f] + '=' + e(daten.antworten[f]));
    for (const f of FELDER) if ((daten.gruende || {})[f]) t.push('g' + LANG[f] + '=' + e(daten.gruende[f]));
    t.push('ende=1');
    const s = t.join('&');
    return (basis == null ? '' : basis) + '#' + s + '&c=' + fnv(s);
  }
  function liesVergleich(m) {
    if (!('ende' in m)) return { fehler: 'abgeschnitten' };
    const a = liesLink(dekodiere(m.a || '')), b = liesLink(dekodiere(m.b || ''));
    if (!a || !b || !a.daten || !b.daten) return { fehler: 'vergleich' };  // auch: kein Vergleich im Vergleich
    return { vergleich: [a.daten, b.daten] };
  }

  // ---------- Texte (DE/EN) ----------
  const T = {
    de: {
      titel: 'Wer bin ich?\nLaut deiner KI.', unter: 'Ein Prompt, ein Link, zehn Poster für Instagram.',
      schutz: 'Deine Antworten verlassen dein Gerät nicht.',
      schritt1: '1. Prompt an deine KI', frei: 'Frei', stabil: 'Stabil',
      modusFrei: 'Frei: deine KI wählt die zehn Antworten selbst. Schnell, aber beim nächsten Mal vielleicht anders.',
      modusStabil: 'Stabil: deine KI schätzt nur zehn Merkmale, die Seite wählt die Antworten aus einem festen Katalog. Gleiches Profil, gleiches Ergebnis.',
      kopieren: 'Prompt kopieren', inChatgpt: 'In ChatGPT öffnen', inClaude: 'In Claude öffnen', inGemini: 'In Gemini öffnen',
      oeffnenHinweis: 'Die Knöpfe kopieren den Prompt und öffnen die App. Bei ChatGPT und Claude steht er schon im Feld, sonst einfügen und senden. Die Erinnerung deiner KI sollte an sein, und nimm einen normalen, keinen temporären Chat.',
      kopiert: 'Prompt kopiert. In deiner KI einfügen und senden.', nichtKopiert: 'Kopieren ging nicht. Markier den Prompt unten und kopier ihn selbst.',
      promptAnsehen: 'Prompt ansehen', schritt2: '2. Den Link antippen, den deine KI schickt',
      schritt2Text: 'Am Ende ihrer Antwort steht ein Link zu dieser Seite. Antippen, und die Poster sind da. Alles steht hinter dem # im Link: diesen Teil schickt dein Browser nie an einen Server, auch nicht an uns.',
      karussell: 'Karussell 4:5', teilen: 'Teilen', zip: 'Als ZIP laden',
      zitatePruefen: 'Zitate prüfen, bevor du postest', zitateText: 'Diese Sätze landen öffentlich auf den Bildern. Rot: Wörter aus der Warnliste (Gesundheit, Geld, Beziehungen, Adressen, Arbeit), zunächst aus. Lies jedes Zitat selbst.',
      zitateAus: 'Zitate weglassen', caption: 'Text für deinen Post', captionKopieren: 'Text kopieren',
      begruendungen: 'Begründungen dazu', begruendungenText: 'Die Antworten stehen fest. Prompt B bittet deine KI um je einen Grund und schickt einen neuen Link mit denselben Antworten.',
      promptBKopieren: 'Prompt B kopieren',
      vergleichTitel: 'Mit Freund*in vergleichen', vergleichText: 'Schick deinen Link einer Freundin oder einem Freund. Füg hier ihren oder seinen Link ein, dann stehen beide nebeneinander.',
      meinLink: 'Meinen Link kopieren', vergleichen: 'Vergleichen', vergleichLink: 'Vergleichslink kopieren',
      einfuegen: 'Link kaputt? Antwort einfügen', einfuegenText: 'Kopier die ganze Antwort deiner KI hier hinein, mit Link oder JSON. Die Seite sucht sich die Antworten heraus.',
      mehr: 'Mehr Text einfügen (Erklärungen, Zitate)', mehrText: 'Den zweiten Block aus der Antwort deiner KI (JSON mit „erklaerungen“ und „momente“). Die Zitate prüfst du danach oben.',
      uebernehmen: 'Übernehmen',
      fussSchutz: 'Datenschutz: Diese Seite hat keinen Server-Speicher, kein Tracking und lädt keine fremden Skripte. Deine Antworten stehen nur im Link hinter dem #, und den liest nur dein Browser. Geladen werden nur die Fotos von upload.wikimedia.org (ohne deine Antworten) und, wenn du „Fotos suchen“ drückst, die Suche bei Wikimedia Commons mit dem einen Wort.',
      fussHosten: 'Selbst hosten: den Ordner web/ auf einen beliebigen statischen Host legen (z. B. GitHub Pages), Adresse in web/config.js eintragen. Kein Build.',
      fehler_abgeschnitten: 'Der Link ist abgeschnitten: es fehlt das Ende („ende=1“). Kopier den ganzen Link noch einmal oder füg die ganze Antwort unten ein.',
      fehler_pruefsumme: 'Der Link ist beschädigt (Prüfsumme stimmt nicht). Kopier ihn noch einmal vollständig.',
      fehler_version: 'Diese Link-Version kennt die Seite nicht.', fehler_profil: 'Das Profil im Link ist ungültig: p braucht genau zehn Ziffern von 1 bis 5.',
      fehler_leer: 'Im Link stehen keine Antworten.', fehler_vergleich: 'Einer der beiden Links im Vergleich ist unvollständig.',
      fehler_freund: 'Das ist kein vollständiger Link dieser Seite.', fehler_einfuegen: 'Darin habe ich keine Antworten gefunden.',
      fehler_katalog: 'Der Katalog für den Stabil-Modus ließ sich nicht laden.',
      ok: n => n + ' Poster fertig. Wisch zur Seite, um alle zu sehen.',
      geteilt: 'Geteilt.', zipFertig: 'ZIP gespeichert. Entpacken und die Bilder der Reihe nach posten.',
      linkKopiert: 'Link kopiert.', captionKopiert: 'Text kopiert.',
      fotoFrei: 'Fotos: je Kategorie ein vorausgewähltes Stimmungsfoto, frei lizenziert von Wikimedia Commons. „Fotos suchen“ fragt Commons nach deinem Antwortwort (nur dieses Wort geht raus).',
      fotoStandard: 'Fotos: vorausgewählt nach deinem Typ, frei lizenziert von Wikimedia Commons. Nachweis steht auf jedem Bild und im Text unten.',
      gemeinsam: n => n === 0 ? 'Keine gleiche Antwort. Gegensätze ziehen sich an?' : n + (n === 1 ? ' gleiche Antwort' : ' gleiche Antworten'),
      gleichesMerkmal: (m, n) => 'Ihr liegt bei ' + n + ' von 10 Merkmalen höchstens einen Punkt auseinander' + (m.length ? ', am deutlichsten bei: ' + m.join(', ') : '') + '.',
      gleicherTyp: (k, t) => 'Gleicher Typ bei ' + k + ': ' + t,
      captionText: (ki) => 'Ich habe ' + ki + ' gefragt, wer ich bin. Zehn Antworten, ein Poster pro Antwort.',
      fotos: 'Fotos', frag: ki => 'Frag ' + ki + ': Wer bin ich?',
      typ: 'Typ', ohneFoto: 'ohne Foto', suchen: 'Fotos zu meinen Antworten suchen',
      gefunden: n => n + ' Fotos gefunden (Wikimedia Commons, freie Lizenzen). Prüf, ob sie passen.',
    },
    en: {
      titel: 'Who am I?\nAccording to your AI.', unter: 'One prompt, one link, ten posters for Instagram.',
      schutz: 'Your answers never leave your device.',
      schritt1: '1. A prompt for your AI', frei: 'Free', stabil: 'Stable',
      modusFrei: 'Free: your AI picks the ten answers itself. Quick, but next time it may say something else.',
      modusStabil: 'Stable: your AI only rates ten traits, and the page picks the answers from a fixed catalogue. Same profile, same result.',
      kopieren: 'Copy prompt', inChatgpt: 'Open in ChatGPT', inClaude: 'Open in Claude', inGemini: 'Open in Gemini',
      oeffnenHinweis: 'The buttons copy the prompt and open the app. ChatGPT and Claude have it in the box already; elsewhere paste and send. Your AI\'s memory should be on; use a normal chat, not a temporary one.',
      kopiert: 'Prompt copied. Paste it into your AI and send.', nichtKopiert: 'Copying failed. Select the prompt below and copy it yourself.',
      promptAnsehen: 'Show prompt', schritt2: '2. Tap the link your AI sends back',
      schritt2Text: 'At the end of its reply there is a link to this page. Tap it and the posters are there. Everything sits after the # in the link: browsers never send that part to a server, not to us either.',
      karussell: 'Carousel 4:5', teilen: 'Share', zip: 'Download ZIP',
      zitatePruefen: 'Check the quotes before you post', zitateText: 'These sentences end up public on the images. Red: words from the warning list (health, money, relationships, addresses, work), off by default. Read every quote yourself.',
      zitateAus: 'Leave out quotes', caption: 'Text for your post', captionKopieren: 'Copy text',
      begruendungen: 'Reasons', begruendungenText: 'The answers are fixed. Prompt B asks your AI for one reason each and sends a new link with the same answers.',
      promptBKopieren: 'Copy prompt B',
      vergleichTitel: 'Compare with a friend', vergleichText: 'Send your link to a friend. Paste their link here to see both side by side.',
      meinLink: 'Copy my link', vergleichen: 'Compare', vergleichLink: 'Copy comparison link',
      einfuegen: 'Link broken? Paste the reply', einfuegenText: 'Paste your AI\'s whole reply here, with the link or JSON. The page finds the answers.',
      mehr: 'Paste more text (explanations, quotes)', mehrText: 'The second block from your AI\'s reply (JSON with "explanations" and "moments"). Check the quotes above afterwards.',
      uebernehmen: 'Apply',
      fussSchutz: 'Privacy: this page has no server storage, no tracking and loads no third-party scripts. Your answers live only in the link after the #, which only your browser reads. The only other requests are the photos from upload.wikimedia.org (without your answers) and, if you press "search photos", the Wikimedia Commons search with that one word.',
      fussHosten: 'Self-hosting: put the web/ folder on any static host (e.g. GitHub Pages) and set the address in web/config.js. No build step.',
      fehler_abgeschnitten: 'This link is cut off: its end ("ende=1") is missing. Copy the whole link again, or paste the whole reply below.',
      fehler_pruefsumme: 'This link is damaged (checksum mismatch). Copy it again in full.',
      fehler_version: 'The page does not know this link version.', fehler_profil: 'The profile in the link is invalid: p needs exactly ten digits from 1 to 5.',
      fehler_leer: 'The link has no answers.', fehler_vergleich: 'One of the two links in the comparison is incomplete.',
      fehler_freund: 'That is not a complete link from this page.', fehler_einfuegen: 'I found no answers in that.',
      fehler_katalog: 'The catalogue for stable mode could not be loaded.',
      ok: n => n + ' posters ready. Swipe to see them all.',
      geteilt: 'Shared.', zipFertig: 'ZIP saved. Unzip and post the images in order.',
      linkKopiert: 'Link copied.', captionKopiert: 'Text copied.',
      fotoFrei: 'Photos: one preselected mood photo per category, openly licensed from Wikimedia Commons. "Search photos" asks Commons for your answer word (only that word is sent).',
      fotoStandard: 'Photos: preselected for your type, openly licensed from Wikimedia Commons. Credits are on every image and in the text below.',
      gemeinsam: n => n === 0 ? 'Not a single answer in common. Opposites attract?' : n + (n === 1 ? ' answer in common' : ' answers in common'),
      gleichesMerkmal: (m, n) => 'You are within one point on ' + n + ' of 10 traits' + (m.length ? ', clearest on: ' + m.join(', ') : '') + '.',
      gleicherTyp: (k, t) => 'Same type for ' + k + ': ' + t,
      captionText: (ki) => 'I asked ' + ki + ' who I am. Ten answers, one poster each.',
      fotos: 'Photos', frag: ki => 'Ask ' + ki + ': who am I?',
      typ: 'Type', ohneFoto: 'no photo', suchen: 'Search photos for my answers',
      gefunden: n => n + ' photos found (Wikimedia Commons, free licences). Check that they fit.',
    },
  };
  let sprache = /^de\b/i.test(navigator.language || '') ? 'de' : 'en';
  const t = k => T[sprache][k];

  // ---------- Prompts ----------
  const TRAITS_DE = 'neugier (1 bleibt beim Bewährten, 5 sucht ständig Neues), tempo (1 gemächlich, 5 schnell), energie (1 ruhig, 5 energiegeladen), gefuehl (1 Kopf, 5 Gefühl), gesellig (1 lieber für sich, 5 lieber mit anderen), risiko (1 vorsichtig, 5 wagemutig), waerme (1 mag es kühl und reduziert, 5 warm und üppig), spontan (1 plant, 5 spontan), urban (1 Natur, 5 Stadt), humor (1 ernst, 5 verspielt)';
  const TRAITS_EN = 'curiosity (1 sticks with what works, 5 always after something new), pace (1 unhurried, 5 fast), energy (1 calm, 5 energetic), emotion (1 head, 5 heart), social (1 prefers being alone, 5 prefers others), risk (1 careful, 5 bold), warmth (1 likes things cool and minimal, 5 warm and rich), spontaneity (1 plans, 5 spontaneous), city (1 nature, 5 city), playfulness (1 serious, 5 playful)';
  const SCHUTZ = {
    de: 'Datenschutz, streng: Das Ergebnis wird öffentlich gepostet. Nichts zu Gesundheit, Geld, Beziehungen oder Familie, keine Namen anderer Personen, nichts über Arbeit, Kunden oder Arbeitgeber, keine Adressen oder Wohnorte, nichts zu Religion, Politik oder Sexualität. Im Zweifel allgemein umschreiben. Erfinde nichts.',
    en: 'Privacy, strictly: the result will be posted publicly. Nothing about health, money, relationships or family, no names of other people, nothing about work, clients or employers, no addresses or places I live, nothing about religion, politics or sexuality. When in doubt, paraphrase in general terms. Invent nothing.',
  };
  const KODIER = {
    de: 'Kodiere jeden Wert für URLs: Leerzeichen als %20, & als %26, # als %23, ? als %3F, Umlaute und ß als UTF-8 (ä = %C3%A4). Ersetze nur die Platzhalter in Großbuchstaben. „ende=1“ steht immer ganz am Schluss.',
    en: 'URL-encode every value: space as %20, & as %26, # as %23, ? as %3F, non-ASCII letters as UTF-8 (é = %C3%A9). Replace only the placeholders in capitals. "ende=1" always comes last.',
  };
  function basis() { return CFG.basis || (location.origin + location.pathname); }
  function promptText(modus, lang) {
    const b = basis();
    if (modus === 'stabil') {
      return lang === 'de'
        ? 'Schätze mich auf zehn festen Merkmalen ein, gestützt nur auf das, was du aus unseren früheren Chats und deiner Erinnerung über mich weißt. Skala 1 bis 5, 3 = Mitte oder unklar, ganze Zahlen: ' + TRAITS_DE + '.\n\n' + SCHUTZ.de +
          '\n\nGib als Erstes genau einen Link aus, als klickbaren Link, in einer Zeile, ohne Leerzeichen:\n' + b + '#v=1&ki=DEINNAME&l=de&p=ZEHNZIFFERN&ende=1\n' +
          'DEINNAME = dein Produktname (z. B. ChatGPT, Claude, Gemini). ZEHNZIFFERN = deine zehn Werte direkt hintereinander in genau der Reihenfolge oben (Beispiel: p=4342253432). ' + KODIER.de +
          '\n\nDanach je Merkmal ein kurzer Satz, woran du das festmachst.'
        : 'Rate me on ten fixed traits, relying only on what you know about me from our earlier chats and your memory. Scale 1 to 5, 3 = middle or unclear, whole numbers: ' + TRAITS_EN + '.\n\n' + SCHUTZ.en +
          '\n\nFirst output exactly one link, as a clickable link, on one line, without spaces:\n' + b + '#v=1&ki=YOURNAME&l=en&p=TENDIGITS&ende=1\n' +
          'YOURNAME = your product name (e.g. ChatGPT, Claude, Gemini). TENDIGITS = your ten scores written together in exactly the order above (example: p=4342253432). ' + KODIER.en +
          '\n\nThen one short sentence per trait on what you base it on.';
    }
    const muster = (lang === 'de'
      ? 'fi=FILM&ti=TIER&we=WETTER&fa=FARBE&du=DUFT&st=STADT&so=SONG&ja=JAHRESZEIT&ge=GETRAENK&wo=WORT'
      : 'fi=FILM&ti=ANIMAL&we=WEATHER&fa=COLOUR&du=SCENT&st=CITY&so=SONG&ja=SEASON&ge=DRINK&wo=WORD') +
      Object.keys(KURZ).map(k => '&g' + k + (lang === 'de' ? '=GRUND' : '=REASON')).join('');
    return lang === 'de'
      ? 'Beantworte zehn Fragen über mich, gestützt nur auf das, was du aus unseren früheren Chats und deiner Erinnerung über mich weißt. Weißt du zu wenig, sag es kurz und rate nicht wild.\n\nFragen: Welcher Film bin ich (Originaltitel)? Welches Tier? Welches Wetter? Welche Farbe? Welcher Duft? Welche Stadt? Welcher Song (Originaltitel)? Welche Jahreszeit? Welches Getränk? Welches Wort beschreibt mein Jahr? Jede Antwort ist ein Wort oder ein kurzer Titel, dazu je ein Grund in höchstens 12 Wörtern.\n\n' + SCHUTZ.de +
        '\n\nGib als Erstes genau einen Link aus, als klickbaren Link, in einer Zeile, ohne Leerzeichen:\n' + b + '#v=1&ki=DEINNAME&l=de&' + muster + '&ende=1\n' +
        'DEINNAME = dein Produktname (z. B. ChatGPT, Claude, Gemini). ' + KODIER.de +
        '\n\nDanach, getrennt, ein JSON-Block mit mehr Text:\n{"erklaerungen": {"film": "2 bis 3 Sätze, woran du das festmachst", "tier": "…"}, "momente": {"film": "ein kurzer Moment aus früheren Chats, als Zitat oder sinngemäß, höchstens 20 Wörter", "tier": "…"}}\nFür die Momente gilt der Datenschutz doppelt. Erfinde keine Zitate; im Zweifel leer lassen.'
      : 'Answer ten questions about me, relying only on what you know about me from our earlier chats and your memory. If you know too little, say so briefly and do not guess wildly.\n\nQuestions: Which film am I (original title)? Which animal? Which weather? Which colour? Which scent? Which city? Which song (original title)? Which season? Which drink? Which word describes my year? Each answer is one word or a short title, plus one reason of at most 12 words.\n\n' + SCHUTZ.en +
        '\n\nFirst output exactly one link, as a clickable link, on one line, without spaces:\n' + b + '#v=1&ki=YOURNAME&l=en&' + muster + '&ende=1\n' +
        'YOURNAME = your product name (e.g. ChatGPT, Claude, Gemini). ' + KODIER.en +
        '\n\nThen, separately, one JSON block with more text:\n{"explanations": {"film": "2 to 3 sentences on what you base it on", "animal": "…"}, "moments": {"film": "one short moment from earlier chats, quoted or paraphrased, at most 20 words", "animal": "…"}}\nThe privacy rules apply twice for moments. Do not invent quotes; when in doubt, leave it empty.';
  }
  function promptB(daten, lang) {
    const e = encodeURIComponent;
    const fest = FELDER.map(f => LANG[f] + '=' + e(daten.antworten[f] || '')).join('&');
    const gr = Object.keys(KURZ).map(k => '&g' + k + (lang === 'de' ? '=GRUND' : '=REASON')).join('');
    const liste = FELDER.map(f => (lang === 'de' ? f : KANON[f]) + ' = ' + (daten.antworten[f] || '')).join(', ');
    return lang === 'de'
      ? 'Meine zehn Antworten stehen fest. Ändere keine davon: ' + liste + '.\n\nSchreib zu jeder einen Grund in höchstens 12 Wörtern, gestützt nur auf unsere früheren Chats und deine Erinnerung. ' + SCHUTZ.de +
        '\n\nGib genau einen Link aus, als klickbaren Link, in einer Zeile, ohne Leerzeichen. Übernimm alles bis auf die Platzhalter GRUND unverändert:\n' + basis() + '#v=1&ki=' + e(daten.ki || 'KI') + '&l=de&p=' + daten.profil + '&' + fest + gr + '&ende=1\n' + KODIER.de
      : 'My ten answers are fixed. Do not change any of them: ' + liste + '.\n\nWrite one reason of at most 12 words for each, relying only on our earlier chats and your memory. ' + SCHUTZ.en +
        '\n\nOutput exactly one link, as a clickable link, on one line, without spaces. Keep everything except the REASON placeholders unchanged:\n' + basis() + '#v=1&ki=' + e(daten.ki || 'AI') + '&l=en&p=' + daten.profil + '&' + fest + gr + '&ende=1\n' + KODIER.en;
  }

  // ---------- Zustand ----------
  const zustand = { modus: 'frei', format: 'story', daten: null, mehr: { erklaerungen: {}, momente: {} }, zitateAus: false, zitateFrei: {}, gesucht: {}, katalog: null, typen: {}, leinwaende: [] };
  let FOTOS = null;

  // ---------- Oberfläche ----------
  function texte() {
    document.documentElement.lang = sprache;
    document.querySelectorAll('[data-t]').forEach(el => {
      const v = T[sprache][el.dataset.t];
      if (typeof v !== 'string') return;
      if (el.dataset.t === 'titel') { el.textContent = ''; v.split('\n').forEach((z, i) => { if (i) el.appendChild(document.createElement('br')); el.appendChild(document.createTextNode(z)); }); }
      else el.textContent = v;
    });
    $('modusText').textContent = t(zustand.modus === 'stabil' ? 'modusStabil' : 'modusFrei');
    $('spracheDe').setAttribute('aria-pressed', sprache === 'de'); $('spracheEn').setAttribute('aria-pressed', sprache === 'en');
    $('freundLink').placeholder = basis() + '#v=1&…';
    $('promptText').value = promptText(zustand.modus, sprache);
    document.title = sprache === 'de' ? 'Wer bin ich? Laut deiner KI.' : 'Who am I? According to your AI.';
  }
  function melde(id, text, fehler) { const el = $(id); el.textContent = text || ''; el.classList.toggle('fehler', !!fehler); }
  async function kopiere(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* weiter unten */ }
    const ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select(); let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    ta.remove(); return ok;
  }
  // „In … öffnen“: Keine dieser Apps dokumentiert offiziell einen Link mit vorausgefülltem Prompt (geprüft 14.12.2026).
  // Darum kopiert jeder Knopf zuerst den Prompt. ChatGPT und Claude bekommen zusätzlich ?q= (dieselben Links wie die „Open in …“-Knöpfe vieler Doku-Seiten).
  const ZIELE = {
    chatgpt: p => 'https://chatgpt.com/?q=' + encodeURIComponent(p),
    claude: p => 'https://claude.ai/new?q=' + encodeURIComponent(p),
    gemini: () => 'https://gemini.google.com/app',
  };
  async function oeffne(ki) {
    const p = promptText(zustand.modus, sprache);
    const ok = await kopiere(p);
    melde('kopiertMeldung', t(ok ? 'kopiert' : 'nichtKopiert'), !ok);
    window.open(ZIELE[ki](p), '_blank', 'noopener,noreferrer');
  }

  // ---------- Fotos ----------
  async function ladeFotos() {
    if (FOTOS) return FOTOS;
    try { FOTOS = await (await fetch('fotos.json')).json(); } catch (e) { FOTOS = { kategorien: {}, standard: {} }; }
    return FOTOS;
  }
  function ladeBild(url) {
    return new Promise(res => {
      const img = new Image(); img.crossOrigin = 'anonymous'; img.referrerPolicy = 'no-referrer';
      img.onload = () => res(img); img.onerror = () => res(null); img.src = url;
    });
  }
  function fotoFuer(feld) {
    if (zustand.gesucht[feld]) return zustand.gesucht[feld];
    const kan = KANON[feld], typ = zustand.typen[kan];
    const k = (FOTOS.kategorien || {})[kan] || {};
    return (typ && k[typ.id]) || (FOTOS.standard || {})[kan] || null;
  }
  // Freier Modus, auf Knopfdruck: Wikimedia Commons nach dem Antwortwort fragen (nur dieses Wort geht raus).
  // Film und Song nie: Standbilder, Plakate und Cover gehören den Rechteinhabern.
  const FREI = /^(cc0|public domain|pd|cc[ -]by(-sa)?[ -]\d(\.\d)?)/i;
  const ohneTags = s => String(s || '').replace(/<[^>]*>/g, '').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ').trim().slice(0, 80);
  async function sucheFoto(wort) {
    const u = 'https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrnamespace=6&gsrlimit=12' +
      '&gsrsearch=' + encodeURIComponent(wort + ' filetype:bitmap') + '&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1280' +
      '&iiextmetadatafilter=LicenseShortName|Artist';
    const r = await fetch(u, { referrerPolicy: 'no-referrer', credentials: 'omit' });
    const seiten = Object.values(((await r.json()).query || {}).pages || {}).sort((a, b) => (a.index || 0) - (b.index || 0));
    for (const s of seiten) {
      const ii = (s.imageinfo || [])[0]; if (!ii || !ii.thumburl || ii.width < 1000) continue;
      const lic = ohneTags(((ii.extmetadata || {}).LicenseShortName || {}).value);
      if (!FREI.test(lic) || /nc|nd/i.test(lic.replace(/^cc[ -]by(-sa)?/i, ''))) continue;
      if (!/^https:\/\/upload\.wikimedia\.org\//.test(ii.thumburl)) continue;
      return { bild: ii.thumburl, autor: ohneTags(((ii.extmetadata || {}).Artist || {}).value) || 'unbekannt', lizenz: lic, quelle: ii.descriptionurl, fokus: null };
    }
    return null;
  }
  async function fotosSuchen() {
    melde('teilenMeldung', '…');
    let n = 0;
    for (const f of FELDER) {
      if (f === 'film' || f === 'song' || !zustand.daten.antworten[f]) continue;
      try { const x = await sucheFoto(zustand.daten.antworten[f]); if (x) { zustand.gesucht[f] = x; n++; } } catch (e) { /* Standardfoto bleibt */ }
    }
    melde('teilenMeldung', T[sprache].gefunden(n));
    await zeigePoster();
  }
  function nachweis(f) { return f ? (sprache === 'de' ? 'Foto: ' : 'Photo: ') + f.autor + ', ' + f.lizenz + ', Wikimedia Commons' : ''; }

  // ---------- Katalog (Stabil) ----------
  async function katalog() {
    if (zustand.katalog) return zustand.katalog;
    const man = await (await fetch('katalog/v1/manifest.json')).json(), kategorien = {};
    for (const [cat, info] of Object.entries(man.kategorien)) {
      const buf = new Uint8Array(await (await fetch('katalog/v1/' + info.datei)).arrayBuffer());
      if (window.crypto && crypto.subtle) {
        const hex = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buf))).map(b => b.toString(16).padStart(2, '0')).join('');
        if (hex !== info.sha256) throw new Error('sha256 ' + cat);
      }
      kategorien[cat] = JSON.parse(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
    }
    zustand.katalog = { version: man.version, kennung: man.kennung, kategorien };
    return zustand.katalog;
  }
  const PROFIL_KEYS = ['neugier', 'tempo', 'energie', 'gefuehl', 'gesellig', 'risiko', 'waerme', 'spontan', 'urban', 'humor'];

  // ---------- Poster ----------
  function posterDaten(feld, extra) {
    const d = zustand.daten, m = zustand.mehr;
    return Object.assign({
      antworten: d.antworten, gruende: d.gruende, erklaerungen: m.erklaerungen, momente: m.momente,
      ki: d.ki || 'ChatGPT', lang: d.lang || sprache, handle: d.handle, seite: CFG.seite || '',
      zitate: !zustand.zitateAus, zitateFrei: zustand.zitateFrei,
      archetypen: Object.fromEntries(Object.entries(zustand.typen).map(([k, v]) => [ZU_FELD[k], v.name])),
    }, extra || {});
  }
  let schriften = null;
  function schriftenLaden() {
    if (!schriften) schriften = Promise.all(['PCond', 'PExp', 'PMed', 'PXB', 'PInterR', 'PInterB', 'PMono', 'PMonoB', 'PTitelWeit', 'PBill', 'PBillB', 'PAnton', 'PExpBlack', 'PWideLight', 'PBric', 'PSerifIt']
      .map(f => document.fonts.load('40px ' + f))).catch(() => null);
    return schriften;
  }
  async function zeigePoster() {
    await schriftenLaden();
    const strip = $('streifen'); strip.textContent = '';
    zustand.leinwaende = [];
    await ladeFotos();
    const bilder = {};
    await Promise.all(FELDER.map(async f => { const info = fotoFuer(f); bilder[f] = info ? { info, img: await ladeBild(info.bild) } : null; }));
    const fmt = zustand.format;
    for (const [i, f] of FELDER.entries()) {
      if (!zustand.daten.antworten[f]) continue;
      const b = bilder[f], ex = { bilder: b && b.img ? [{ bild: b.img, fokus: b.info.fokus }] : [], fotoNachweis: b && b.img ? nachweis(b.info) : '' };
      const c = document.createElement('canvas');
      P.render(c, posterDaten(f, ex), { stil: 'foto', format: fmt, kategorie: f, scale: 1 });
      c.setAttribute('role', 'img'); c.setAttribute('aria-label', f + ': ' + zustand.daten.antworten[f]);
      c.dataset.name = String(i + 1).padStart(2, '0') + '-' + KANON[f];
      strip.appendChild(c); zustand.leinwaende.push(c);
      if (c.__geteilt && fmt === 'story') {
        const w = document.createElement('canvas');
        P.render(w, posterDaten(f, ex), { stil: 'warum', format: fmt, kategorie: f, scale: 1 });
        w.dataset.name = c.dataset.name + '-why'; strip.appendChild(w); zustand.leinwaende.push(w);
      }
    }
    if (fmt === 'feed') {
      const s = document.createElement('canvas');
      const b = bilder.wort;
      P.render(s, posterDaten('wort', { bilder: b && b.img ? [{ bild: b.img, fokus: b.info.fokus }] : [] }), { stil: 'belege', format: 'feed', kategorie: 'wort', scale: 1 });
      s.dataset.name = '11-summary'; strip.appendChild(s); zustand.leinwaende.push(s);
    }
    zustand.bilder = bilder;
    $('fotoInfo').textContent = t(zustand.daten.profil ? 'fotoStandard' : 'fotoFrei');
    $('caption').value = caption();
    melde('linkMeldung', T[sprache].ok(zustand.leinwaende.length));
    document.documentElement.dataset.poster = String(zustand.leinwaende.length);
  }
  function caption() {
    const d = zustand.daten, ki = d.ki || 'ChatGPT', z = [T[sprache].captionText(ki), ''];
    const namen = D.CATEGORY_NAMES[sprache];
    for (const f of FELDER) if (d.antworten[f]) z.push(namen[KANON[f]] + ': ' + d.antworten[f]);
    const fotos = FELDER.map(f => zustand.bilder && zustand.bilder[f] && zustand.bilder[f].img ? zustand.bilder[f].info : null).filter(Boolean);
    if (fotos.length) {
      z.push('', t('fotos') + ':');
      const gesehen = new Set();
      for (const f of fotos) { if (gesehen.has(f.quelle)) continue; gesehen.add(f.quelle); z.push('• ' + f.autor + ', ' + f.lizenz + ', ' + f.quelle); }
    }
    z.push('', T[sprache].frag(ki) + (CFG.seite ? ' · ' + CFG.seite : ''));
    return z.join('\n');
  }
  function zitateZeigen() {
    const liste = $('zitatListe'); liste.textContent = '';
    const ks = FELDER.filter(f => zustand.mehr.momente[f]);
    $('zitatBox').hidden = !ks.length; if (ks.length) $('zitatBox').open = true;
    for (const f of ks) {
      const roh = zustand.mehr.momente[f], warn = D.sensitive(roh);
      if (warn.length && zustand.zitateFrei[f] == null) zustand.zitateFrei[f] = false;
      const l = document.createElement('label'); if (warn.length) l.className = 'warn';
      const c = document.createElement('input'); c.type = 'checkbox'; c.checked = zustand.zitateFrei[f] !== false;
      c.addEventListener('change', () => { zustand.zitateFrei[f] = c.checked; zeigePoster(); });
      const s = document.createElement('span'); s.textContent = D.CATEGORY_NAMES[sprache][KANON[f]] + ': ' + D.shorten(roh) + (warn.length ? '  (' + warn.join(', ') + ')' : '');
      l.append(c, s); liste.appendChild(l);
    }
  }

  // ---------- Link übernehmen ----------
  async function uebernehme(daten) {
    zustand.daten = daten; zustand.typen = {}; zustand.gesucht = {};
    if (daten.lang && daten.lang !== sprache) { sprache = daten.lang; texte(); }
    if (daten.profil) {
      let kat;
      try { kat = await katalog(); } catch (e) { melde('linkMeldung', t('fehler_katalog'), true); return; }
      const werte = Object.fromEntries(PROFIL_KEYS.map((k, i) => [k, +daten.profil[i]]));
      const erg = D.result(kat, werte, daten.lang || sprache);
      const vonKi = daten.antworten, gr = daten.gruende; daten.antworten = {}; daten.gruende = {};
      for (const [cat, r] of Object.entries(erg)) {
        const f = ZU_FELD[cat]; daten.antworten[f] = r.name;
        zustand.typen[cat] = { id: r.archetyp, name: r.archetyp_name };
        // Gründe aus Prompt B gelten nur, wenn die KI die Antwort nicht verändert hat
        if (gr[f] && String(vonKi[f] || '').trim().toLowerCase() === r.name.toLowerCase()) daten.gruende[f] = gr[f];
      }
      $('stabilB').hidden = false; $('suchen').hidden = true;
    } else { $('stabilB').hidden = true; $('suchen').hidden = false; }
    $('ergebnis').hidden = false; $('posterBereich').hidden = false; $('vergleich').hidden = true;
    zitateZeigen();
    await zeigePoster();
    $('ergebnis').scrollIntoView({ block: 'start' });
  }
  async function ausHash() {
    const r = liesLink(location.hash);
    if (!r) return;
    $('ergebnis').hidden = false;
    if (r.fehler) { $('posterBereich').hidden = true; melde('linkMeldung', t('fehler_' + r.fehler), true); $('einfuegenBox').open = true; document.documentElement.dataset.linkFehler = r.fehler; return; }
    if (r.vergleich) { zeigeVergleich(r.vergleich); return; }
    await uebernehme(r.daten);
  }

  // ---------- Vergleich ----------
  async function zeigeVergleich(paar) {
    $('ergebnis').hidden = true; $('vergleich').hidden = false;
    const [a, b] = paar, namen = D.CATEGORY_NAMES[sprache];
    let kat = null;
    if (a.profil || b.profil) { try { kat = await katalog(); } catch (e) { kat = null; } }
    const typen = [{}, {}];
    for (const [i, d] of [a, b].entries()) if (d.profil && kat) {
      const werte = Object.fromEntries(PROFIL_KEYS.map((k, j) => [k, +d.profil[j]]));
      for (const [cat, r] of Object.entries(D.result(kat, werte, sprache))) { d.antworten[ZU_FELD[cat]] = r.name; typen[i][cat] = r; }
    }
    const tab = $('vergleichTabelle'); tab.textContent = '';
    const zelle = (text, cls) => { const el = document.createElement('div'); el.textContent = text; if (cls) el.className = cls; tab.appendChild(el); };
    zelle('', 'kopf'); zelle(a.ki || 'A', 'kopf'); zelle(b.ki || 'B', 'kopf');
    let gleich = 0; const liste = $('gemeinsamListe'); liste.textContent = '';
    for (const f of FELDER) {
      const x = a.antworten[f] || '–', y = b.antworten[f] || '–', g = x !== '–' && x.trim().toLowerCase() === y.trim().toLowerCase();
      if (g) gleich++;
      zelle(namen[KANON[f]], 'lab'); zelle(x, g ? 'gleich' : ''); zelle(y, g ? 'gleich' : '');
      const ta = typen[0][KANON[f]], tb = typen[1][KANON[f]];
      if (!g && ta && tb && ta.archetyp === tb.archetyp) { const li = document.createElement('li'); li.textContent = T[sprache].gleicherTyp(namen[KANON[f]], ta.archetyp_name); liste.appendChild(li); }
    }
    $('gemeinsam').textContent = T[sprache].gemeinsam(gleich);
    if (a.profil && b.profil) {
      const nah = PROFIL_KEYS.filter((k, i) => Math.abs(+a.profil[i] - +b.profil[i]) <= 1);
      const deutlich = PROFIL_KEYS.filter((k, i) => +a.profil[i] === +b.profil[i] && +a.profil[i] !== 3).map(k => traitName(k));
      const li = document.createElement('li'); li.textContent = T[sprache].gleichesMerkmal(deutlich, nah.length); liste.insertBefore(li, liste.firstChild);
    }
    zustand.vergleich = [a, b];
    document.documentElement.dataset.vergleich = String(gleich);
  }
  function traitName(k) {
    const tr = (D.TRAITS || []).find(x => x[0] === k);
    return tr ? (sprache === 'de' ? tr[1] : tr[2]) : k;
  }

  // ---------- Teilen, ZIP ----------
  const CRC = (() => { const tab = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; tab[n] = c >>> 0; } return tab; })();
  function crc32(b) { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  // ZIP ohne Kompression (JPEGs sind schon komprimiert): lokale Kopfzeilen, Zentralverzeichnis, Ende
  function zip(dateien) {
    const enc = new TextEncoder(), teile = [], zentral = []; let off = 0;
    for (const { name, daten } of dateien) {
      const n = enc.encode(name), crc = crc32(daten), h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(8, 0, true);
      h.setUint32(14, crc, true); h.setUint32(18, daten.length, true); h.setUint32(22, daten.length, true); h.setUint16(26, n.length, true);
      teile.push(new Uint8Array(h.buffer), n, daten);
      const z = new DataView(new ArrayBuffer(46));
      z.setUint32(0, 0x02014b50, true); z.setUint16(4, 20, true); z.setUint16(6, 20, true);
      z.setUint32(16, crc, true); z.setUint32(20, daten.length, true); z.setUint32(24, daten.length, true); z.setUint16(28, n.length, true); z.setUint32(42, off, true);
      zentral.push(new Uint8Array(z.buffer), n);
      off += 30 + n.length + daten.length;
    }
    const zg = zentral.reduce((s, x) => s + x.length, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, dateien.length, true); e.setUint16(10, dateien.length, true); e.setUint32(12, zg, true); e.setUint32(16, off, true);
    return new Blob([...teile, ...zentral, new Uint8Array(e.buffer)], { type: 'application/zip' });
  }
  const alsBlob = c => new Promise(res => c.toBlob(res, 'image/jpeg', 0.95));
  async function dateien() {
    const out = [];
    for (const c of zustand.leinwaende) {
      const b = await alsBlob(c);
      if (b) out.push(new File([b], 'wer-bin-ich-' + zustand.format + '-' + c.dataset.name + '.jpg', { type: 'image/jpeg' }));
    }
    return out;
  }
  async function zipLaden() {
    const fs = await dateien();
    const blob = zip(await Promise.all(fs.map(async f => ({ name: f.name, daten: new Uint8Array(await f.arrayBuffer()) }))));
    const url = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = url; a.download = 'wer-bin-ich-' + zustand.format + '.zip'; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    melde('teilenMeldung', t('zipFertig'));
    document.documentElement.dataset.zip = String(blob.size);
  }
  async function teilen() {
    const fs = await dateien();
    if (navigator.canShare && navigator.canShare({ files: fs })) {
      try { await navigator.share({ files: fs, text: caption() }); melde('teilenMeldung', t('geteilt')); return; }
      catch (e) { if (e && e.name === 'AbortError') return; }
    }
    await zipLaden();  // Fallback: Desktop-Browser und alles ohne Dateien-Teilen
  }

  // ---------- Verdrahtung ----------
  document.addEventListener('DOMContentLoaded', () => {
    texte();
    $('spracheDe').addEventListener('click', () => { sprache = 'de'; texte(); if (zustand.daten) zeigePoster(); });
    $('spracheEn').addEventListener('click', () => { sprache = 'en'; texte(); if (zustand.daten) zeigePoster(); });
    $('modus').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      zustand.modus = b.dataset.v; $('modus').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); texte();
    });
    $('kopieren').addEventListener('click', async () => { const ok = await kopiere(promptText(zustand.modus, sprache)); melde('kopiertMeldung', t(ok ? 'kopiert' : 'nichtKopiert'), !ok); if (!ok) $('promptText').closest('details').open = true; });
    document.querySelectorAll('[data-ki]').forEach(b => b.addEventListener('click', () => oeffne(b.dataset.ki)));
    $('format').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      zustand.format = b.dataset.v; $('format').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); zeigePoster();
    });
    $('zitateAus').addEventListener('change', e => { zustand.zitateAus = e.target.checked; zeigePoster(); });
    $('teilen').addEventListener('click', teilen);
    $('zip').addEventListener('click', zipLaden);
    $('suchen').addEventListener('click', fotosSuchen);
    $('captionKopieren').addEventListener('click', async () => { melde('teilenMeldung', t((await kopiere($('caption').value)) ? 'captionKopiert' : 'nichtKopiert')); });
    $('promptBKopieren').addEventListener('click', async () => { const ok = await kopiere(promptB(zustand.daten, sprache)); melde('teilenMeldung', t(ok ? 'kopiert' : 'nichtKopiert'), !ok); });
    $('meinLink').addEventListener('click', async () => {
      const d = Object.assign({}, zustand.daten); if (d.profil) { d.antworten = {}; d.gruende = {}; }
      melde('teilenMeldung', t((await kopiere(baueLink(d, basis()))) ? 'linkKopiert' : 'nichtKopiert'));
    });
    $('vergleichen').addEventListener('click', () => {
      const r = liesLink($('freundLink').value);
      if (!r || r.fehler || !r.daten) { melde('teilenMeldung', t('fehler_freund'), true); return; }
      const ich = Object.assign({}, zustand.daten); if (ich.profil) { ich.antworten = {}; ich.gruende = {}; }
      const a = baueLink(ich, ''), b = baueLink(r.daten, '');
      location.hash = 'vs=1&a=' + encodeURIComponent(a) + '&b=' + encodeURIComponent(b) + '&ende=1';
    });
    $('vergleichLink').addEventListener('click', async () => { melde('vergleichMeldung', t((await kopiere(location.href)) ? 'linkKopiert' : 'nichtKopiert')); });
    $('antwortUebernehmen').addEventListener('click', async () => {
      const text = $('antwortText').value;
      const m = text.match(/#v=1&[^\s<>"')\]]*/);  // ein Link irgendwo in der Antwort
      if (m) { const r = liesLink(m[0]); if (r && r.daten) { await uebernehme(r.daten); mehrAus(text); return; } }
      const p = D.parse(text);
      if (!Object.keys(p.answers).length) { melde('linkMeldung', t('fehler_einfuegen'), true); $('ergebnis').hidden = false; return; }
      const d = { antworten: {}, gruende: {}, ki: p.ki || '', lang: p.lang || sprache, handle: p.handle || '' };
      for (const [k, v] of Object.entries(p.answers)) d.antworten[ZU_FELD[k]] = v;
      for (const [k, v] of Object.entries(p.reasons)) d.gruende[ZU_FELD[k]] = v;
      mehrAus(text, true);
      await uebernehme(d);
    });
    $('mehrUebernehmen').addEventListener('click', () => { mehrAus($('mehrText').value); if (zustand.daten) zeigePoster(); });
    window.addEventListener('hashchange', ausHash);
    ausHash();
    document.documentElement.dataset.bereit = '1';
  });
  function mehrAus(text, still) {
    const p = D.parse(text);
    const e = {}, m = {};
    for (const [k, v] of Object.entries(p.explanations)) e[ZU_FELD[k]] = v;
    for (const [k, v] of Object.entries(p.moments)) m[ZU_FELD[k]] = v;
    if (Object.keys(e).length || Object.keys(m).length) { zustand.mehr = { erklaerungen: e, momente: m }; zustand.zitateFrei = {}; zitateZeigen(); }
    else if (!still) melde('linkMeldung', t('fehler_einfuegen'), true);
  }

  window.WerBinIchLink = { liesLink, baueLink, fnv, promptText, promptB };
})();
