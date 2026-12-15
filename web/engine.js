/* Kopie von src/engine.js (tools/build.py). Nicht hier ändern. */
/* Poster-Engine: zeichnet alle Stile auf <canvas>. Vorschau, Download und
   die Beispielbilder laufen durch denselben Code. Keine Abhängigkeiten. */
(function () {
  'use strict';

  // ---------- Fragen (feste Reihenfolge, Schlüssel = JSON-Schlüssel) ----------
  const FRAGEN = [
    { key: 'film',       label: 'Film',       frage: 'Welcher Film bin ich?' },
    { key: 'tier',       label: 'Tier',       frage: 'Welches Tier bin ich?' },
    { key: 'wetter',     label: 'Wetter',     frage: 'Welches Wetter bin ich?' },
    { key: 'farbe',      label: 'Farbe',      frage: 'Welche Farbe bin ich?' },
    { key: 'duft',       label: 'Duft',       frage: 'Welcher Duft bin ich?' },
    { key: 'stadt',      label: 'Stadt',      frage: 'Welche Stadt bin ich?' },
    { key: 'song',       label: 'Song',       frage: 'Welcher Song bin ich?' },
    { key: 'jahreszeit', label: 'Jahreszeit', frage: 'Welche Jahreszeit bin ich?' },
    { key: 'getraenk',   label: 'Getränk',    frage: 'Welches Getränk bin ich?' },
    { key: 'wort',       label: 'Mein Wort',  frage: 'Welches Wort beschreibt mein Jahr?' },
  ];

  // ---------- Formate ----------
  // safeTop/safeBottom: Bereiche, die Instagram in der Story mit Profilzeile
  // bzw. Antwortfeld überdeckt. Dort steht nichts Wichtiges.
  const FORMATE = {
    story: { w: 1080, h: 1920, safeTop: 270, safeBottom: 340, mx: 72 },
    feed:  { w: 1080, h: 1350, safeTop: 64,  safeBottom: 64,  mx: 80 },
  };

  // ---------- Farbwörter → Hex ----------
  const FARBEN = [
    ['electric blue', '#2747FF'], ['elektrisch blau', '#2747FF'], ['elektroblau', '#2747FF'],
    ['kobaltblau', '#1F45B8'], ['cobalt', '#1F45B8'], ['mitternachtsblau', '#1B2350'], ['midnight', '#1B2350'],
    ['navy', '#1B2A4A'], ['marineblau', '#1B2A4A'], ['himmelblau', '#7FB6EE'], ['sky', '#7FB6EE'],
    ['eisblau', '#BFE0F2'], ['petrol', '#0E5A63'], ['türkis', '#1BB3A6'], ['turquoise', '#1BB3A6'],
    ['teal', '#127A74'], ['mint', '#9EE6C4'], ['smaragd', '#118C5A'], ['emerald', '#118C5A'],
    ['salbei', '#9AAE8C'], ['sage', '#9AAE8C'], ['oliv', '#6B6B2A'], ['olive', '#6B6B2A'],
    ['waldgrün', '#1E4D2B'], ['forest', '#1E4D2B'], ['tannengrün', '#1E4D2B'], ['neongrün', '#5BFF5B'],
    ['lime', '#B8F33A'], ['limette', '#B8F33A'], ['grün', '#1F8A4C'], ['green', '#1F8A4C'],
    ['zitronengelb', '#F6E43A'], ['senf', '#D5A021'], ['mustard', '#D5A021'], ['ocker', '#C58B2A'],
    ['gold', '#C9A227'], ['gelb', '#F5D90A'], ['yellow', '#F5D90A'], ['orange', '#FF6A13'],
    ['terrakotta', '#C2552D'], ['terracotta', '#C2552D'], ['rost', '#A4442A'], ['rust', '#A4442A'],
    ['koralle', '#FF6F5E'], ['coral', '#FF6F5E'], ['pfirsich', '#FFB38A'], ['peach', '#FFB38A'],
    ['kirschrot', '#B0132B'], ['cherry', '#B0132B'], ['bordeaux', '#6D1A2A'], ['burgund', '#6D1A2A'],
    ['burgundy', '#6D1A2A'], ['weinrot', '#6D1A2A'], ['rot', '#E0241B'], ['red', '#E0241B'],
    ['magenta', '#E0218A'], ['pink', '#FF5FA2'], ['rosa', '#F7A8C4'], ['rosé', '#F2C1C8'],
    ['lavendel', '#B9A6E3'], ['lavender', '#B9A6E3'], ['flieder', '#B9A6E3'], ['violett', '#6B3FD1'],
    ['violet', '#6B3FD1'], ['lila', '#7B47C9'], ['purple', '#6B3FD1'], ['aubergine', '#3D1E3F'],
    ['blau', '#2453D6'], ['blue', '#2453D6'], ['silber', '#BFC3C8'], ['silver', '#BFC3C8'],
    ['grau', '#8A8D91'], ['grey', '#8A8D91'], ['gray', '#8A8D91'], ['anthrazit', '#2E3236'],
    ['beige', '#E3D3B8'], ['sand', '#D9C29A'], ['creme', '#F2E8D5'], ['cream', '#F2E8D5'],
    ['braun', '#6B4226'], ['brown', '#6B4226'], ['schwarz', '#121212'], ['black', '#121212'],
    ['weiß', '#F4F2EC'], ['weiss', '#F4F2EC'], ['white', '#F4F2EC'],
  ];
  const ERSATZ = ['#2747FF', '#E0241B', '#1F8A4C', '#FF6A13', '#6B3FD1', '#0E5A63', '#C2552D'];

  function farbeAusWort(wort) {
    const w = String(wort || '').toLowerCase().trim();
    if (/^#[0-9a-f]{6}$/.test(w)) return w.toUpperCase();
    for (const [name, hex] of FARBEN) if (w.includes(name)) return hex;
    let h = 0; for (const c of w) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return ERSATZ[h % ERSATZ.length];
  }

  function rgb(hex) { const n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function luminanz(hex) {
    return rgb(hex).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); })
      .reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  }
  function kontrast(a, b) { const x = luminanz(a), y = luminanz(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  const TINTE = '#0D0D0F', PAPIER = '#F4F1EA';
  // Farbe als Fläche auf Papier: zu helle Farben (Weiß, Creme) werden Tinte
  function aufPapier(hex) { return kontrast(hex, PAPIER) >= 1.6 ? hex : TINTE; }
  function tinteAuf(hex) { return kontrast(hex, '#FFFFFF') >= kontrast(hex, TINTE) ? '#FFFFFF' : TINTE; }

  // ---------- Schrift ----------
  const F = {
    cond: 'PCond', exp: 'PExp', med: 'PMed', xb: 'PXB',
    ir: 'PInterR', ib: 'PInterB', mono: 'PMono', monoB: 'PMonoB',
    titelWeit: 'PTitelWeit', bill: 'PBill', billB: 'PBillB', serifIt: 'PSerifIt',
  };
  const font = (px, fam) => `${px}px ${fam}`;
  const GROSS = s => String(s || '').toLocaleUpperCase('de-DE');

  function textBreite(ctx, text, px, fam, tracking) {
    ctx.font = font(px, fam);
    const t = tracking || 0;
    return ctx.measureText(text).width + Math.max(0, [...text].length - 1) * t * px;
  }
  // größte Schrift, die in Breite und Maximalhöhe passt
  function passend(ctx, text, fam, maxW, maxPx, minPx, tracking) {
    let lo = minPx || 8, hi = maxPx;
    if (textBreite(ctx, text, hi, fam, tracking) <= maxW) return hi;
    for (let i = 0; i < 18; i++) {
      const mid = (lo + hi) / 2;
      if (textBreite(ctx, text, mid, fam, tracking) <= maxW) lo = mid; else hi = mid;
    }
    return Math.floor(lo);
  }
  function schreib(ctx, text, x, y, px, fam, farbe, opt) {
    opt = opt || {};
    ctx.font = font(px, fam);
    ctx.fillStyle = farbe;
    ctx.textBaseline = opt.base || 'alphabetic';
    const t = (opt.tracking || 0) * px;
    const w = textBreite(ctx, text, px, fam, opt.tracking);
    let sx = x;
    if (opt.align === 'right') sx = x - w; else if (opt.align === 'center') sx = x - w / 2;
    if (!t) { ctx.textAlign = 'left'; ctx.fillText(text, sx, y); return w; }
    ctx.textAlign = 'left';
    for (const ch of text) { ctx.fillText(ch, sx, y); sx += ctx.measureText(ch).width + t; }
    return w;
  }
  // Text in höchstens zwei Zeilen umbrechen, wenn das größer wird
  function zweiZeilen(ctx, text, fam, maxW, maxPxEine, maxPxZwei, tracking) {
    const eine = passend(ctx, text, fam, maxW, maxPxEine, 8, tracking);
    const worte = text.split(/\s+/);
    if (worte.length < 2) return { zeilen: [text], px: eine };
    let best = null;
    for (let i = 1; i < worte.length; i++) {
      const a = worte.slice(0, i).join(' '), b = worte.slice(i).join(' ');
      const px = Math.min(passend(ctx, a, fam, maxW, maxPxZwei, 8, tracking), passend(ctx, b, fam, maxW, maxPxZwei, 8, tracking));
      if (!best || px > best.px) best = { zeilen: [a, b], px };
    }
    return best.px > eine * 1.25 ? best : { zeilen: [text], px: eine };
  }

  // ---------- Körnung (deterministisch) ----------
  function rauschen(ctx, w, h, staerke, seed) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); const img = g.createImageData(w, h); const d = img.data;
    let s = seed >>> 0 || 1;
    for (let i = 0; i < d.length; i += 4) {
      s ^= s << 13; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      const v = s & 255; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    ctx.save(); ctx.globalAlpha = staerke; ctx.globalCompositeOperation = 'overlay';
    ctx.drawImage(c, 0, 0); ctx.restore();
  }

  function seedAus(data) { let h = 7; for (const c of JSON.stringify(data.antworten)) h = (h * 33 + c.charCodeAt(0)) >>> 0; return h; }

  function fussZeile(ctx, fmt, y, farbe, daten, ausrichtung) {
    const px = 24;
    schreib(ctx, 'frag ' + daten.ki + ': wer bin ich?', fmt.mx, y, px, F.ir, farbe);
    if (daten.handle) schreib(ctx, daten.handle, fmt.w - fmt.mx, y, px, F.ib, farbe, { align: 'right' });
  }

  // =====================================================================
  // Stil A · "Karte": Sammelkarte. Dein Wort = Kartenname, Tier = Motiv,
  // Wetter = Element, der Rest sind die Werte.
  // =====================================================================
  function mischen(hex, mit, anteil) {
    const a = rgb(hex), b = rgb(mit);
    return '#' + a.map((v, i) => Math.round(v * (1 - anteil) + b[i] * anteil).toString(16).padStart(2, '0')).join('');
  }
  function rundRechteck(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function stilKarte(ctx, fmt, d) {
    const story = fmt.h > 1500;
    const akzent = aufPapier(d.farbe), A = d.antworten;
    const grund = mischen(akzent, '#0C0C0E', 0.78);
    ctx.fillStyle = grund; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const kTop = story ? 300 : 64, kUnten = story ? 1560 : 1262;
    const kh = kUnten - kTop, kw = Math.round(kh * 0.716), kx = (fmt.w - kw) / 2;
    const u = kw / 900;
    // Karte: schwarzer Rand, Papierfeld
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 60 * u; ctx.shadowOffsetY = 24 * u;
    ctx.fillStyle = TINTE; rundRechteck(ctx, kx, kTop, kw, kh, 34 * u); ctx.fill(); ctx.restore();
    const pad = 26 * u, px0 = kx + pad, py0 = kTop + pad, pw = kw - 2 * pad, ph = kh - 2 * pad;
    ctx.fillStyle = PAPIER; rundRechteck(ctx, px0, py0, pw, ph, 18 * u); ctx.fill();
    const ix = px0 + 30 * u, iw = pw - 60 * u;
    // Kopf: Name + Jahr
    let y = py0 + 30 * u;
    const name = GROSS(A.wort);
    const nPx = passend(ctx, name, F.cond, iw - 130 * u, 104 * u);
    schreib(ctx, name, ix - 2 * u, y + 92 * u, nPx, F.cond, TINTE);
    schreib(ctx, String(d.jahr), ix + iw, y + 40 * u, 30 * u, F.monoB, TINTE, { align: 'right' });
    schreib(ctx, 'MEIN WORT', ix + iw, y + 82 * u, 20 * u, F.mono, TINTE, { align: 'right' });
    y += 118 * u;
    // Motiv: dein Tier, groß, auf deiner Farbe
    const artH = ph * 0.37;
    ctx.fillStyle = akzent; rundRechteck(ctx, ix, y, iw, artH, 10 * u); ctx.fill();
    const artInk = tinteAuf(akzent);
    schreib(ctx, 'TIER', ix + 24 * u, y + 44 * u, 22 * u, F.monoB, artInk, { tracking: 0.08 });
    const tier = GROSS(A.tier);
    const z = zweiZeilen(ctx, tier, F.cond, iw - 48 * u, artH * 0.74, artH * 0.4);
    const lh = z.px * 0.86;
    let ty = y + artH - 26 * u - lh * (z.zeilen.length - 1);
    for (const zl of z.zeilen) { schreib(ctx, zl, ix + 22 * u, ty, z.px, F.cond, artInk); ty += lh; }
    y += artH + 22 * u;
    // Element-Zeile
    ctx.fillStyle = TINTE; ctx.fillRect(ix, y, iw, 3 * u);
    y += 50 * u;
    const elLbl = 'ELEMENT';
    const lw = schreib(ctx, elLbl, ix, y, 22 * u, F.monoB, TINTE, { tracking: 0.08 });
    const el = GROSS(A.wetter);
    schreib(ctx, el, ix + iw, y + 4 * u, passend(ctx, el, F.cond, iw - lw - 40 * u, 50 * u), F.cond, TINTE, { align: 'right' });
    y += 26 * u;
    ctx.fillRect(ix, y, iw, 3 * u);
    // Werte
    const werte = [['FILM', A.film], ['FARBE', A.farbe], ['DUFT', A.duft], ['STADT', A.stadt], ['SONG', A.song], ['JAHRESZEIT', A.jahreszeit], ['GETRÄNK', A.getraenk]];
    const fussH = 64 * u;
    const reihe = (py0 + ph - fussH - y) / werte.length;
    werte.forEach(([l, w], i) => {
      const ry = y + reihe * i;
      if (i) { ctx.globalAlpha = 0.25; ctx.fillStyle = TINTE; ctx.fillRect(ix, ry, iw, 2 * u); ctx.globalAlpha = 1; }
      const base = ry + reihe * 0.5 + 14 * u;
      const lbw = schreib(ctx, l, ix, base - 3 * u, 21 * u, F.mono, TINTE, { tracking: 0.04 });
      const wort = GROSS(w);
      schreib(ctx, wort, ix + iw, base + 4 * u, passend(ctx, wort, F.cond, iw - lbw - 36 * u, Math.min(48 * u, reihe * 0.62)), F.cond, TINTE, { align: 'right' });
    });
    // Fuß in der Karte
    ctx.fillStyle = TINTE; ctx.fillRect(ix, py0 + ph - fussH, iw, 3 * u);
    const fy = py0 + ph - 24 * u;
    schreib(ctx, 'frag ' + d.ki + ': wer bin ich?', ix, fy, 21 * u, F.ir, TINTE);
    if (d.handle) schreib(ctx, d.handle, ix + iw, fy, 21 * u, F.ib, TINTE, { align: 'right' });
    rauschen(ctx, fmt.w, fmt.h, 0.06, seedAus(d));
  }

  // =====================================================================
  // Stil D · "Stapel" (auch Grundlage fürs Karussell): zehn Zeilen, jede Antwort so groß wie die Zeile erlaubt
  // =====================================================================
  function stilStapel(ctx, fmt, d) {
    const bg = d.farbe, ink = tinteAuf(bg);
    ctx.fillStyle = bg; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const story = fmt.h > 1500;
    const top = story ? fmt.safeTop + 10 : 70;
    const unten = story ? fmt.h - fmt.safeBottom + 20 : fmt.h - 60;
    const labelW = story ? 190 : 200;

    // Kopf
    const kopfPx = story ? 30 : 28;
    schreib(ctx, 'WER BIN ICH?', fmt.mx, top + kopfPx, kopfPx, F.ib, ink, { tracking: 0.04 });
    schreib(ctx, 'LAUT ' + GROSS(d.ki) + ' ' + d.jahr, fmt.w - fmt.mx, top + kopfPx, kopfPx, F.ir, ink, { align: 'right', tracking: 0.04 });

    const listeTop = top + kopfPx + (story ? 34 : 26);
    const fussH = story ? 56 : 52;
    const listeUnten = unten - fussH;
    // Zeile 10 (Mein Wort) bekommt die doppelte Höhe
    const n = 9, einheit = (listeUnten - listeTop) / (n + 3.3);
    const zeileH = einheit, heldH = einheit * 3.3;
    ctx.fillStyle = ink;
    let y = listeTop;
    for (let i = 0; i < 10; i++) {
      const q = FRAGEN[i];
      const held = q.key === 'wort';
      const h = held ? heldH : zeileH;
      // Linie
      ctx.globalAlpha = 1; ctx.fillStyle = ink; ctx.fillRect(fmt.mx, y, fmt.w - 2 * fmt.mx, story ? 3 : 2.5);
      const nr = String(i + 1).padStart(2, '0');
      const lblPx = story ? 22 : 20;
      schreib(ctx, nr, fmt.mx, y + lblPx + 16, lblPx, F.monoB, ink);
      schreib(ctx, GROSS(q.label), fmt.mx + lblPx * 1.9, y + lblPx + 16, lblPx, F.mono, ink, { tracking: 0.02 });
      const wort = GROSS(d.antworten[q.key]);
      if (!held) {
        const x0 = fmt.mx + labelW, maxW = fmt.w - fmt.mx - x0;
        const px = passend(ctx, wort, F.cond, maxW, Math.round(h * 0.86));
        schreib(ctx, wort, fmt.w - fmt.mx, y + h * 0.5 + px * 0.36 + 4, px, F.cond, ink, { align: 'right' });
      } else {
        const maxW = fmt.w - 2 * fmt.mx;
        const z = zweiZeilen(ctx, wort, F.cond, maxW, Math.round(h * 0.86), Math.round(h * 0.44));
        const lh = z.px * 0.86;
        const block = lh * z.zeilen.length;
        let by = y + (h - block) / 2 + lh * 0.84 + 16;
        for (const zl of z.zeilen) { schreib(ctx, zl, fmt.mx - z.px * 0.02, by, z.px, F.cond, ink); by += lh; }
      }
      y += h;
    }
    ctx.fillRect(fmt.mx, y, fmt.w - 2 * fmt.mx, story ? 3 : 2.5);
    rauschen(ctx, fmt.w, fmt.h, 0.07, seedAus(d));
    fussZeile(ctx, fmt, unten - 6, ink, d);
  }

  // =====================================================================
  // Stil B · "Beleg": Kassenbon über dich, Summe = dein Wort des Jahres
  // =====================================================================
  function strichcode(ctx, x, y, w, h, text, farbe) {
    let s = 2166136261;
    for (const c of text) { s ^= c.charCodeAt(0); s = Math.imul(s, 16777619) >>> 0; }
    const balken = [];
    let summe = 0;
    while (summe < w) {
      s ^= s << 13; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      const b = 1 + (s % 4), l = 1 + ((s >>> 8) % 3);
      balken.push([summe, b]); summe += b + l;
    }
    const einheit = w / summe;
    ctx.fillStyle = farbe;
    for (const [bx, bw] of balken) ctx.fillRect(x + bx * einheit, y, bw * einheit, h);
  }
  function zacken(ctx, y, w, tiefe, oben, farbe) {
    ctx.fillStyle = farbe; ctx.beginPath();
    const schritt = 24;
    if (oben) { ctx.moveTo(0, 0); ctx.lineTo(0, y); for (let x = 0; x <= w + schritt; x += schritt) ctx.lineTo(x + schritt / 2, y + ((x / schritt) % 2 ? 0 : tiefe)); ctx.lineTo(w, 0); }
    else { ctx.moveTo(0, y); for (let x = 0; x <= w + schritt; x += schritt) ctx.lineTo(x, y - ((x / schritt) % 2 ? tiefe : 0)); ctx.lineTo(w, y + 9999); ctx.lineTo(0, y + 9999); }
    ctx.closePath(); ctx.fill();
  }
  function stilBeleg(ctx, fmt, d) {
    const story = fmt.h > 1500;
    const akzent = aufPapier(d.farbe);
    ctx.fillStyle = PAPIER; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const rand = story ? 150 : 40, randU = story ? 300 : 40; // unten frei für die Antwortleiste der Story
    // farbiger Grund oben und unten, Papier mit Zackenkante
    ctx.fillStyle = akzent; ctx.fillRect(0, 0, fmt.w, rand); ctx.fillRect(0, fmt.h - randU, fmt.w, randU);
    zacken(ctx, rand, fmt.w, 12, true, akzent);
    ctx.fillStyle = PAPIER; // Papierkante oben neu zeichnen
    ctx.beginPath(); ctx.moveTo(0, rand + 12);
    for (let x = 0; x <= fmt.w + 24; x += 24) ctx.lineTo(x, rand + ((x / 24) % 2 ? 0 : 12));
    ctx.lineTo(fmt.w, rand + 40); ctx.lineTo(0, rand + 40); ctx.closePath(); ctx.fill();
    ctx.fillStyle = akzent;
    ctx.beginPath(); ctx.moveTo(0, fmt.h - randU);
    for (let x = 0; x <= fmt.w + 24; x += 24) ctx.lineTo(x, fmt.h - randU - ((x / 24) % 2 ? 12 : 0));
    ctx.lineTo(fmt.w, fmt.h); ctx.lineTo(0, fmt.h); ctx.closePath(); ctx.fill();

    const mx = story ? 96 : 84, innenW = fmt.w - 2 * mx;
    let y = story ? fmt.safeTop + 40 : rand + 64;
    const linie = (yy, dick) => { ctx.fillStyle = TINTE; ctx.fillRect(mx, yy, innenW, dick || 3); };

    // Kopf
    const kopfPx = passend(ctx, 'WER BIN ICH?', F.exp, innenW, story ? 96 : 84);
    schreib(ctx, 'WER BIN ICH?', fmt.w / 2, y + kopfPx * 0.74, kopfPx, F.exp, TINTE, { align: 'center' });
    y += kopfPx * 0.74 + (story ? 56 : 42);
    const kleinPx = story ? 25 : 22;
    schreib(ctx, 'BELEG, AUSGESTELLT VON ' + GROSS(d.ki), fmt.w / 2, y, kleinPx, F.monoB, TINTE, { align: 'center', tracking: 0.04 });
    y += story ? 28 : 20;
    linie(y); linie(y + 9, 3);
    y += story ? 58 : 46;
    schreib(ctx, 'DATUM ' + d.datum, mx, y, kleinPx, F.mono, TINTE);
    schreib(ctx, '10 FRAGEN', fmt.w - mx, y, kleinPx, F.mono, TINTE, { align: 'right' });
    y += story ? 26 : 18;
    linie(y, 2);

    // Positionen 1 bis 9
    const heldPlatz = story ? 390 : 300;
    const fussPlatz = story ? 152 : 128;
    const ende = fmt.h - randU - fussPlatz - heldPlatz;
    const zeileH = (ende - y) / 9;
    const posPx = Math.min(story ? 40 : 32, zeileH * 0.5);
    for (let i = 0; i < 9; i++) {
      const q = FRAGEN[i];
      const by = y + zeileH * (i + 0.5) + posPx * 0.36;
      const nr = String(i + 1).padStart(2, '0') + ' ' + GROSS(q.label);
      const nrW = schreib(ctx, nr, mx, by, posPx * 0.72, F.mono, TINTE);
      const wort = GROSS(d.antworten[q.key]);
      const px = passend(ctx, wort, F.monoB, innenW - nrW - 40, posPx);
      schreib(ctx, wort, fmt.w - mx, by, px, F.monoB, TINTE, { align: 'right' });
    }
    y = ende;
    linie(y, 2);
    // Summe
    y += story ? 56 : 44;
    schreib(ctx, 'SUMME ' + d.jahr, mx, y, kleinPx, F.monoB, TINTE, { tracking: 0.04 });
    schreib(ctx, '1 WORT', fmt.w - mx, y, kleinPx, F.mono, TINTE, { align: 'right' });
    const wort = GROSS(d.antworten.wort);
    const raum = heldPlatz - (story ? 100 : 96);
    const z = zweiZeilen(ctx, wort, F.cond, innenW, Math.round(raum * 0.95), Math.round(raum * 0.5));
    const lh = z.px * 0.86;
    let by = y + (story ? 26 : 18) + (raum - lh * z.zeilen.length) / 2 + lh * 0.86;
    for (const zl of z.zeilen) { schreib(ctx, zl, fmt.w / 2, by, z.px, F.cond, TINTE, { align: 'center' }); by += lh; }
    y += heldPlatz - (story ? 44 : 36);
    linie(y); linie(y + 9, 3);
    // Strichcode + Fuß
    y += story ? 38 : 28;
    const codeH = story ? 64 : 46;
    strichcode(ctx, mx, y, innenW * 0.42, codeH, JSON.stringify(d.antworten), TINTE);
    schreib(ctx, 'frag ' + d.ki + ': wer bin ich?', fmt.w - mx, y + codeH * 0.42, story ? 24 : 20, F.mono, TINTE, { align: 'right' });
    if (d.handle) schreib(ctx, d.handle, fmt.w - mx, y + codeH * 0.95, story ? 24 : 20, F.monoB, TINTE, { align: 'right' });
    rauschen(ctx, fmt.w, fmt.h, 0.06, seedAus(d));
  }

  // =====================================================================
  // Stil C · "Kino": Filmplakat, dein Wort des Jahres ist der Titel
  // =====================================================================
  function stilKino(ctx, fmt, d) {
    const story = fmt.h > 1500;
    const bg = '#0C0C0E', ink = '#F2EFE8', akzent = akzentLesbar(d.farbe, '#0C0C0E');
    const A = d.antworten, mx = fmt.mx, innenW = fmt.w - 2 * mx;
    ctx.fillStyle = bg; ctx.fillRect(0, 0, fmt.w, fmt.h);

    // Aufbau von unten nach oben, damit nichts in die Antwortleiste rutscht
    const fussY = story ? fmt.h - fmt.safeBottom + 36 : fmt.h - 52;
    const startY = fussY - (story ? 92 : 66);
    const reiheH = story ? 112 : 88, lbl = story ? 20 : 16;
    const blockTop = startY - (story ? 66 : 50) - 3 * reiheH;
    const tagY = blockTop - (story ? 72 : 50);
    const titel = GROSS(A.wort);
    const z = zweiZeilen(ctx, titel, F.cond, innenW, story ? 330 : 200, story ? 200 : 120, 0.01);
    const lh = z.px * 0.84;
    const titelUnten = tagY - (story ? 58 : 42);
    const titelOben = titelUnten - lh * z.zeilen.length;

    // Held: Finsternis in deiner Farbe, harte Kanten, Titel liegt auf dem unteren Rand
    const r = story ? 400 : 270;
    const cx = fmt.w / 2, cy = titelOben - r * 0.38;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, fmt.w, titelOben + lh * 0.05); ctx.clip();
    ctx.fillStyle = akzent; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = bg; ctx.beginPath(); ctx.arc(cx - r * 0.2, cy + r * 0.15, r * 0.99, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    rauschen(ctx, fmt.w, fmt.h, 0.1, seedAus(d));

    const kleinPx = story ? 24 : 20;
    const kopfY = story ? fmt.safeTop + 8 : 66;
    schreib(ctx, 'WER BIN ICH? LAUT ' + GROSS(d.ki), fmt.w / 2, Math.min(kopfY, cy - r - 30), kleinPx, F.ib, ink, { align: 'center', tracking: 0.16 });

    let ty = titelOben + lh * 0.92;
    for (const zl of z.zeilen) { schreib(ctx, zl, fmt.w / 2, ty, z.px, F.cond, ink, { align: 'center', tracking: 0.01 }); ty += lh; }
    const tag = 'Ein Film über ' + d.jahr + ', im Geist von ' + A.film + '.';
    schreib(ctx, tag, fmt.w / 2, tagY, passend(ctx, tag, F.med, innenW, story ? 32 : 26, 14), F.med, ink, { align: 'center' });

    const zeilen = [['HAUPTROLLE', A.tier], ['GEDREHT IN', A.stadt], ['SOUNDTRACK', A.song],
      ['WETTERLAGE', A.wetter], ['DUFTNOTE', A.duft], ['AN DER BAR', A.getraenk]];
    const spalteW = (innenW - 48) / 2;
    zeilen.forEach(([l, w], i) => {
      const x = mx + (i % 2) * (spalteW + 48), yy = blockTop + Math.floor(i / 2) * reiheH;
      ctx.globalAlpha = 0.62; schreib(ctx, l, x, yy, lbl, F.ir, ink, { tracking: 0.14 }); ctx.globalAlpha = 1;
      const wort = GROSS(w);
      const px = passend(ctx, wort, F.cond, spalteW, story ? 60 : 44);
      schreib(ctx, wort, x, yy + 10 + (story ? 60 : 44) * 0.9, px, F.cond, ink, { tracking: 0.01 });
    });
    ctx.fillStyle = ink; ctx.globalAlpha = 0.3; ctx.fillRect(mx, startY - (story ? 62 : 46), innenW, 2); ctx.globalAlpha = 1;
    const start = 'AB ' + GROSS(A.jahreszeit) + ' IM KINO';
    const sPx = passend(ctx, start, F.cond, innenW * 0.6, story ? 54 : 40);
    schreib(ctx, start, mx, startY, sPx, F.cond, akzent);
    const fl = 'IN ' + GROSS(A.farbe);
    schreib(ctx, fl, fmt.w - mx, startY, passend(ctx, fl, F.ib, innenW * 0.38, story ? 24 : 20, 10, 0.1), F.ib, ink, { align: 'right', tracking: 0.1 });
    ctx.globalAlpha = 0.7; fussZeile(ctx, fmt, fussY, ink, d); ctx.globalAlpha = 1;
  }
  function akzentLesbar(akzent, bg) {
    if (kontrast(akzent, bg) >= 3) return akzent;
    // zu dunkel auf Schwarz: aufhellen
    const [r, g, b] = rgb(akzent); const m = x => Math.round(x + (255 - x) * 0.55);
    return '#' + [m(r), m(g), m(b)].map(v => v.toString(16).padStart(2, '0')).join('');
  }

  // =====================================================================
  // Karussell (Feed 4:5): Titel, eine Folie je Frage, Schlussfolie
  // =====================================================================
  function folieAnzahl() { return 12; }
  function stilFolie(ctx, fmt, d, nr) {
    const bg = d.farbe, ink = tinteAuf(bg);
    const mx = fmt.mx, innenW = fmt.w - 2 * mx;
    if (nr === 0) { // Titel: Karte mit verdeckten Antworten, das Wischen deckt sie auf
      const grund = mischen(aufPapier(d.farbe), '#0C0C0E', 0.78);
      ctx.fillStyle = grund; ctx.fillRect(0, 0, fmt.w, fmt.h);
      const weiss = '#FFFFFF';
      const z = ['10 FRAGEN AN ' + GROSS(d.ki) + ':', 'WER BIN ICH?'];
      const px = passend(ctx, z[0], F.cond, innenW, 150);
      let y = 70 + px * 0.86;
      for (const zl of z) { schreib(ctx, zl, fmt.w / 2, y, px, F.cond, weiss, { align: 'center' }); y += px * 0.88; }
      // verdeckte Karte
      const verdeckt = Object.assign({}, d, { antworten: {} });
      for (const q of FRAGEN) verdeckt.antworten[q.key] = '?';
      const c = document.createElement('canvas'); c.width = 1080; c.height = 1350;
      stilKarte(c.getContext('2d'), FORMATE.feed, verdeckt);
      const kTop = 64, kh = 1262 - 64, kw = Math.round(kh * 0.716), kx = (1080 - kw) / 2;
      const quelle = [kx - 50, kTop - 30, kw + 100, kh + 90];
      const zielH = fmt.h - y - 70, sc = zielH / quelle[3];
      ctx.drawImage(c, quelle[0], quelle[1], quelle[2], quelle[3], (fmt.w - quelle[2] * sc) / 2, y - 10, quelle[2] * sc, zielH);
      const fy = fmt.h - 48;
      if (d.handle) schreib(ctx, d.handle, mx, fy, 26, F.ir, weiss);
      ctx.fillStyle = weiss; pfeilRechts(ctx, fmt.w - mx, fy - 9, 56);
      schreib(ctx, 'Wischen', fmt.w - mx - 74, fy, 26, F.ib, weiss, { align: 'right' });
      return;
    }
    if (nr === 11) { // Schluss: ganzes Poster klein + Aufruf
      ctx.fillStyle = PAPIER; ctx.fillRect(0, 0, fmt.w, fmt.h);
      // Auflösung: dieselbe Karte wie auf dem Titel, jetzt aufgedeckt
      const c = document.createElement('canvas'); c.width = 1080; c.height = 1350;
      stilKarte(c.getContext('2d'), FORMATE.feed, d);
      const kh = 1262 - 64, kw = Math.round(kh * 0.716), kx = (1080 - kw) / 2;
      const h = 930, w = kw * h / kh;
      ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.22)'; ctx.shadowBlur = 44; ctx.shadowOffsetY = 18;
      ctx.fillStyle = TINTE; rundRechteck(ctx, (fmt.w - w) / 2, 90, w, h, 34 * w / 900); ctx.fill(); ctx.restore();
      ctx.save(); rundRechteck(ctx, (fmt.w - w) / 2, 90, w, h, 34 * w / 900); ctx.clip();
      ctx.drawImage(c, kx, 64, kw, kh, (fmt.w - w) / 2, 90, w, h); ctx.restore();
      schreib(ctx, 'UND WAS BIST DU?', fmt.w / 2, 1120, 64, F.cond, TINTE, { align: 'center' });
      const cta = d.cta || 'Frag ' + d.ki + ' dieselben zehn Fragen.';
      schreib(ctx, cta, fmt.w / 2, 1180, passend(ctx, cta, F.med, innenW, 32, 14), F.med, TINTE, { align: 'center' });
      if (d.handle) schreib(ctx, d.handle, fmt.w / 2, 1262, 28, F.ib, TINTE, { align: 'center' });
      return;
    }
    const q = FRAGEN[nr - 1];
    const held = q.key === 'wort';
    ctx.fillStyle = held ? TINTE : bg; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const fg = held ? '#FFFFFF' : ink;
    schreib(ctx, String(nr).padStart(2, '0') + ' / 10', mx, 110, 30, F.monoB, fg);
    schreib(ctx, held ? 'Welches Wort beschreibt mein ' + d.jahr + '?' : q.frage, mx, 190, 44, F.med, fg);
    const wort = GROSS(d.antworten[q.key]);
    const z = zweiZeilen(ctx, wort, F.cond, innenW, 420, 260);
    const lh = z.px * 0.86; let y = (fmt.h - lh * z.zeilen.length) / 2 + lh * 0.86 + 60;
    for (const zl of z.zeilen) { schreib(ctx, zl, mx - z.px * 0.02, y, z.px, F.cond, held ? akzentLesbar(d.farbe, TINTE) : fg); y += lh; }
    ctx.globalAlpha = 0.8; fussZeile(ctx, fmt, fmt.h - 70, fg, d); ctx.globalAlpha = 1;
    rauschen(ctx, fmt.w, fmt.h, 0.07, seedAus(d) + nr);
  }
  function pfeilRechts(ctx, xEnde, y, l) {
    ctx.save(); ctx.lineWidth = 4; ctx.strokeStyle = ctx.fillStyle; ctx.lineCap = 'square';
    ctx.beginPath(); ctx.moveTo(xEnde - l, y); ctx.lineTo(xEnde, y); ctx.moveTo(xEnde - 14, y - 13); ctx.lineTo(xEnde, y); ctx.lineTo(xEnde - 14, y + 13); ctx.stroke(); ctx.restore();
  }

  // =====================================================================
  // Stil E · "Film": acht Bilder aus deinem Film im Raster, in der Mitte der Titel,
  // die übrigen Antworten als Abspann-Block (Billing) darunter.
  // Bilder und Logo kommen vorab geladen über eingabe.bilder / eingabe.logo
  // (TMDB mit eigenem Schlüssel oder eigene Uploads). Ohne Bilder zeichnet
  // die Engine eigene abstrakte Platzhalter, ohne Logo setzt sie den Titel
  // in Archivo (SIL OFL).
  // =====================================================================
  // Raster 2 Spalten × 4 Reihen wie ein Kontaktbogen, das Titelband liegt
  // zwischen Reihe 2 und 3. Im Feed werden die Reihen flacher.
  const FILM_LAYOUT = {
    story: { band: 560, fuge: 6 },
    feed:  { band: 440, fuge: 6 },
  };
  const FILM_KACHELN = 8;
  function filmKacheln(fmt) {
    const L = fmt.h > 1500 ? FILM_LAYOUT.story : FILM_LAYOUT.feed, g = L.fuge, w = fmt.w, halb = (w - g) / 2;
    const reihe = (fmt.h - L.band - 2 * g) / 4;
    const bt = 2 * reihe + g, bu = bt + L.band;
    const ys = [0, reihe + g, bu, bu + reihe + g];
    const kacheln = [];
    for (const y of ys) { kacheln.push([0, y, halb, reihe]); kacheln.push([halb + g, y, halb, reihe]); }
    return { band: [0, bt, w, L.band], kacheln };
  }
  // Kachel-Index an einem Punkt (für Klick in der Vorschau), sonst -1
  function filmKachelBei(format, x, y) {
    const k = filmKacheln(FORMATE[format] || FORMATE.story).kacheln;
    return k.findIndex(([kx, ky, kw, kh]) => x >= kx && x < kx + kw && y >= ky && y < ky + kh);
  }
  // gemeinsamer Farblook über alle Kacheln: Farbton angleichen, Helligkeit bleibt
  function farbLook(ctx, x, y, w, h, farbe, staerke) {
    if (!(staerke > 0)) return;
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    ctx.globalCompositeOperation = 'color'; ctx.globalAlpha = Math.min(1, staerke) * 0.6;
    ctx.fillStyle = farbe; ctx.fillRect(x, y, w, h);
    ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = Math.min(1, staerke) * 0.25;
    ctx.fillRect(x, y, w, h); ctx.restore();
  }
  // Bild formatfüllend und unverzerrt in die Kachel schneiden (cover)
  function zeichneCover(ctx, bild, x, y, w, h, fokus) {
    const bw = bild.naturalWidth || bild.videoWidth || bild.width, bh = bild.naturalHeight || bild.videoHeight || bild.height;
    if (!bw || !bh) return false;
    const s = Math.max(w / bw, h / bh), sw = w / s, sh = h / s;
    const fx = fokus && fokus.x != null ? fokus.x : 0.5, fy = fokus && fokus.y != null ? fokus.y : 0.5;
    const sx = Math.min(bw - sw, Math.max(0, bw * fx - sw / 2)), sy = Math.min(bh - sh, Math.max(0, bh * fy - sh / 2));
    ctx.save(); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(bild, sx, sy, sw, sh, x, y, w, h); ctx.restore();
    return true;
  }
  // Eigene abstrakte Platzhalter (keine Filmmotive): Farbe aus deiner Farb-Antwort
  function platzhalter(ctx, x, y, w, h, nr, akzent, seed, nummer) {
    const [r, g, b] = rgb(akzent);
    const ton = (a, hell) => `rgba(${Math.round(r * hell)},${Math.round(g * hell)},${Math.round(b * hell)},${a})`;
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    const lin = (x0, y0, x1, y1, stops) => { const gr = ctx.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, c]) => gr.addColorStop(o, c)); return gr; };
    ctx.fillStyle = '#050507'; ctx.fillRect(x, y, w, h);
    const m = nr % 8;
    if (m === 0) { // Horizont: Himmel, dünne Lichtkante, dunkler Boden
      const hy = y + h * 0.64;
      ctx.fillStyle = lin(0, y, 0, hy, [[0, '#040406'], [0.7, ton(1, 0.22)], [1, ton(1, 0.55)]]); ctx.fillRect(x, y, w, hy - y);
      ctx.fillStyle = lin(0, hy, 0, y + h, [[0, '#0B0B0E'], [1, '#020203']]); ctx.fillRect(x, hy, w, y + h - hy);
      ctx.fillStyle = lin(x, 0, x + w, 0, [[0, ton(0, 1)], [0.5, 'rgba(235,240,255,0.9)'], [1, ton(0, 1)]]); ctx.fillRect(x, hy - 1.5, w, 3);
    } else if (m === 1) { // große Kugel, Streiflicht von rechts
      const cx = x + w * 0.3, cy = y + h * 1.05, rr = h * 0.95;
      ctx.fillStyle = lin(0, y, 0, y + h, [[0, '#030305'], [1, ton(1, 0.12)]]); ctx.fillRect(x, y, w, h);
      const gr = ctx.createRadialGradient(cx + rr * 0.55, cy - rr * 0.7, rr * 0.05, cx, cy, rr);
      gr.addColorStop(0, ton(1, 0.9)); gr.addColorStop(0.45, ton(1, 0.28)); gr.addColorStop(1, '#030305');
      ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(cx, cy, rr, 0, Math.PI * 2); ctx.fill();
    } else if (m === 2) { // Lichtsäule
      ctx.fillStyle = lin(0, y, 0, y + h, [[0, '#020203'], [1, '#0A0A0D']]); ctx.fillRect(x, y, w, h);
      const sx = x + w * 0.62;
      ctx.fillStyle = lin(sx - w * 0.16, 0, sx + w * 0.16, 0, [[0, ton(0, 1)], [0.5, ton(0.55, 1)], [1, ton(0, 1)]]); ctx.fillRect(sx - w * 0.16, y, w * 0.32, h);
      ctx.fillStyle = 'rgba(240,244,255,0.85)'; ctx.fillRect(sx - 1, y, 2, h);
    } else if (m === 3) { // Dünen: geschichtete Wellen
      ctx.fillStyle = lin(0, y, 0, y + h, [[0, ton(1, 0.7)], [0.6, ton(1, 0.25)], [1, '#030304']]); ctx.fillRect(x, y, w, h);
      for (let i = 0; i < 4; i++) {
        const by = y + h * (0.42 + i * 0.16), amp = h * (0.06 - i * 0.008), ph = (seed % 97) / 15 + i * 1.7;
        ctx.fillStyle = `rgba(4,4,6,${0.55 + i * 0.13})`; ctx.beginPath(); ctx.moveTo(x, y + h);
        for (let k = 0; k <= 40; k++) { const px = x + (w * k) / 40; ctx.lineTo(px, by + Math.sin(k / 40 * Math.PI * 2 + ph) * amp); }
        ctx.lineTo(x + w, y + h); ctx.closePath(); ctx.fill();
      }
    } else if (m === 4) { // Ringe von links
      ctx.fillStyle = '#040406'; ctx.fillRect(x, y, w, h);
      ctx.lineWidth = Math.max(1.5, h * 0.006);
      for (let i = 1; i <= 7; i++) { ctx.strokeStyle = ton(0.12 + i * 0.06, 0.9); ctx.beginPath(); ctx.arc(x - w * 0.05, y + h * 0.5, h * 0.16 * i, -Math.PI / 2, Math.PI / 2); ctx.stroke(); }
    } else if (m === 6) { // Dunst: diagonales Licht
      ctx.fillStyle = lin(x, y, x + w, y + h, [[0, ton(1, 0.75)], [0.45, ton(1, 0.2)], [1, '#030304']]); ctx.fillRect(x, y, w, h);
      ctx.fillStyle = lin(x, y + h, x + w, y, [[0, 'rgba(3,3,4,0.9)'], [0.5, 'rgba(3,3,4,0)'], [1, 'rgba(3,3,4,0)']]); ctx.fillRect(x, y, w, h);
    } else if (m === 7) { // Glut: tiefes Licht am Boden
      ctx.fillStyle = '#030304'; ctx.fillRect(x, y, w, h);
      const gr = ctx.createRadialGradient(x + w * 0.5, y + h * 1.1, 0, x + w * 0.5, y + h * 1.1, h * 1.1);
      gr.addColorStop(0, 'rgba(240,244,255,0.85)'); gr.addColorStop(0.18, ton(1, 0.8)); gr.addColorStop(1, ton(0, 0.5));
      ctx.fillStyle = gr; ctx.fillRect(x, y, w, h);
    } else { // Fenster: heller Ausschnitt mit Gegenlicht
      ctx.fillStyle = lin(0, y, 0, y + h, [[0, '#060608'], [1, ton(1, 0.18)]]); ctx.fillRect(x, y, w, h);
      const fw = w * 0.22, fh = h * 0.62, fx = x + w * 0.5 - fw / 2, fy = y + h * 0.16;
      ctx.fillStyle = lin(0, fy, 0, fy + fh, [[0, 'rgba(236,240,255,0.95)'], [1, ton(1, 0.7)]]); ctx.fillRect(fx, fy, fw, fh);
      ctx.fillStyle = lin(0, fy + fh, 0, y + h, [[0, ton(0.35, 0.8)], [1, ton(0, 0.8)]]); ctx.beginPath(); ctx.moveTo(fx, fy + fh); ctx.lineTo(fx + fw, fy + fh); ctx.lineTo(x + w * 0.9, y + h); ctx.lineTo(x + w * 0.1, y + h); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
    // Nummer der Kachel, damit klar ist: hier gehört ein Bild hin
    if (nummer) schreib(ctx, String(nr + 1).padStart(2, '0'), x + 22, y + 40, 20, F.monoB, 'rgba(255,255,255,0.55)');
  }
  // Logo einfärben, wenn es auf Schwarz zu dunkel wäre
  function logoAufSchwarz(logo) {
    const w = logo.naturalWidth || logo.width, h = logo.naturalHeight || logo.height;
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); g.drawImage(logo, 0, 0);
    let summe = 0, n = 0;
    try {
      const d = g.getImageData(0, 0, w, h).data, schritt = Math.max(4, Math.floor(d.length / 4 / 40000) * 4);
      for (let i = 0; i < d.length; i += schritt) if (d[i + 3] > 128) { summe += (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255; n++; }
    } catch (e) { return logo; }
    if (!n || summe / n >= 0.35) return logo;
    g.globalCompositeOperation = 'source-in'; g.fillStyle = '#F2EFE8'; g.fillRect(0, 0, w, h);
    return c;
  }
  // Billing-Block: kleine Etiketten, große schmale Namen, Zeilen auf gleiche Breite gesetzt
  // Abspann: Zeilen aus [Label, Wert, gedimmt?]. o: lblS (Labelgröße relativ), luft, lh, trL, trV, abst.
  function billing(ctx, zeilen, cx, y, maxW, px, ink, o = {}) {
    const lblF = F.billB, valF = F.bill, lblS = o.lblS || 0.5, luft = o.luft || 0.42, trL = o.trL ?? 0.12, trV = o.trV ?? 0.02, abst = o.abst || 0.16;
    const breite = paare => paare.reduce((s, [l, v], i) => s + textBreite(ctx, l, px * lblS, lblF, trL) + px * abst + textBreite(ctx, v, px, valF, trV) + (i ? px * luft : 0), 0);
    let s = px;
    for (const z of zeilen) { const b = breite(z); if (b > maxW) s = Math.min(s, px * maxW / b); }
    const lh = s * (o.lh || 1.12);
    zeilen.forEach((z, zi) => {
      let x = cx - breite(z) * s / px / 2;
      const by = y + zi * lh;
      z.forEach(([l, v, aus], i) => {
        if (i) x += s * luft;
        ctx.globalAlpha = aus ? 0.55 : 0.78; x += schreib(ctx, l, x, by - s * 0.03, s * lblS, lblF, ink, { tracking: trL });
        ctx.globalAlpha = aus ? 0.65 : 1; x += s * abst;
        x += schreib(ctx, v, x, by, s, valF, ink, { tracking: trV }); ctx.globalAlpha = 1;
      });
    });
    return lh * zeilen.length;
  }
  // =====================================================================
  // Kategorien: dasselbe Raster für jede Antwort (Film, Tier, Wetter …).
  // Akzent je Kategorie nach einer Regel: OKLCH mit fester Helligkeit und
  // Buntheit, nur der Farbton wechselt. Farbe nimmt deine eigene Farbe.
  // =====================================================================
  const KATEGORIEN = {
    film:       { kicker: 'MEIN FILM LAUT CHATGPT',       ton: 285, fam: 'PTitelWeit', gross: true,  tr: 0.2 },
    tier:       { kicker: 'MEIN TIER LAUT CHATGPT',       ton: 225, fam: 'PAnton',     gross: true,  tr: 0.12 },
    wetter:     { kicker: 'MEIN WETTER LAUT CHATGPT',     ton: 100, fam: 'PCond',      gross: true,  tr: 0 },
    farbe:      { kicker: 'MEINE FARBE LAUT CHATGPT',     ton: null, fam: 'PExpBlack', gross: true,  tr: 0 },
    duft:       { kicker: 'MEIN DUFT LAUT CHATGPT',       ton: 50,  fam: 'PWideLight', gross: false, tr: 0.06 },
    stadt:      { kicker: 'MEINE STADT LAUT CHATGPT',     ton: 20,  fam: 'PWideLight', gross: true,  tr: 0.3 },
    song:       { kicker: 'MEIN SONG LAUT CHATGPT',       ton: 330, fam: 'PTitelWeit', gross: true,  tr: 0.12, neon: true },
    jahreszeit: { kicker: 'MEINE JAHRESZEIT LAUT CHATGPT', ton: 145, fam: 'PSerifIt',  gross: false, tr: 0 },
    getraenk:   { kicker: 'MEIN GETRÄNK LAUT CHATGPT',    ton: 75,  fam: 'PBric',      gross: true,  tr: 0 },
    wort:       { kicker: 'MEIN WORT FÜR 2026 LAUT CHATGPT', ton: 185, fam: 'PBric',   gross: false, tr: -0.01 },
  };
  const K_L = 0.76, K_C = 0.12;
  function oklchZuHex(L, C, H) {
    const h = H * Math.PI / 180, a = C * Math.cos(h), b = C * Math.sin(h);
    const l_ = L + 0.3963377774 * a + 0.2158037573 * b, m_ = L - 0.1055613458 * a - 0.0638541728 * b, s_ = L - 0.0894841775 * a - 1.2914855480 * b;
    const l = l_ ** 3, m = m_ ** 3, s = s_ ** 3;
    const lin = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
    return '#' + lin.map(v => { v = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(Math.max(0, v), 1 / 2.4) - 0.055; return Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16).padStart(2, '0'); }).join('');
  }
  function hexZuTon(hex) {
    const [r, g, b] = rgb(hex).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    return (Math.atan2(B, A) * 180 / Math.PI + 360) % 360;
  }
  function katTon(kat, d) { const k = KATEGORIEN[kat]; return k.ton == null ? hexZuTon(d.farbe) : k.ton; }
  function katAkzent(kat, d) { return kat === 'farbe' ? akzentLesbar(d.farbe, '#050506') : oklchZuHex(K_L, K_C, katTon(kat, d)); }

  // ---------- eigene abstrakte Motive je Kategorie (8 Varianten) ----------
  function motiv(ctx, kat, x, y, w, h, v, H, seed) {
    const c = (L, C, a) => `oklch(${L} ${C == null ? 0.1 : C} ${H} / ${a == null ? 1 : a})`;
    const lin = (x0, y0, x1, y1, st) => { const g = ctx.createLinearGradient(x0, y0, x1, y1); st.forEach(([o, f]) => g.addColorStop(o, f)); return g; };
    const rad = (cx, cy, r0, r1, st) => { const g = ctx.createRadialGradient(cx, cy, r0, cx, cy, r1); st.forEach(([o, f]) => g.addColorStop(o, f)); return g; };
    let s = (seed * 9301 + v * 49297) >>> 0 || 1;
    const zufall = () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return (s % 10000) / 10000; };
    const hell = v % 2 === 0; // abwechselnd helle und dunkle Kacheln
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    const himmel = (oben, unten) => { ctx.fillStyle = lin(0, y, 0, y + h, [[0, oben], [1, unten]]); ctx.fillRect(x, y, w, h); };
    const kamm = (basis, amp, freq, farbe, phase, spitz) => {
      ctx.fillStyle = farbe; ctx.beginPath(); ctx.moveTo(x, y + h);
      for (let i = 0; i <= 60; i++) { const t = i / 60, px = x + w * t; let n = Math.sin(t * freq + phase) * 0.6 + Math.sin(t * freq * 2.3 + phase * 1.7) * 0.3 + Math.sin(t * freq * 5.1 + phase) * 0.1; if (spitz) n = 1 - Math.abs(n) * 2; ctx.lineTo(px, y + h * basis - n * amp * h); }
      ctx.lineTo(x + w, y + h); ctx.closePath(); ctx.fill();
    };
    switch (kat) {
      case 'tier': { // Wolf: Bergkämme, Waldkanten, Mond, Dämmerung im Schnee
        himmel(c(hell ? 0.42 : 0.16, 0.05), c(hell ? 0.82 : 0.32, 0.04));
        if (v % 4 < 2) { ctx.fillStyle = rad(x + w * (0.3 + zufall() * 0.4), y + h * 0.3, 0, h * 0.22, [[0, 'rgba(248,250,255,0.95)'], [0.55, 'rgba(240,245,255,0.9)'], [0.62, c(0.85, 0.04, 0.25)], [1, c(0.8, 0.04, 0)]]); ctx.fillRect(x, y, w, h); }
        for (let i = 0; i < 4; i++) kamm(0.45 + i * 0.14, 0.12 - i * 0.015, 3 + i, c((hell ? 0.62 : 0.26) - i * 0.12, 0.05), zufall() * 6, i % 2 === 0);
        if (v >= 4) { ctx.fillStyle = c(0.1, 0.03); for (let i = 0; i < 26; i++) { const tx = x + w * i / 25 + zufall() * 10, th = h * (0.22 + zufall() * 0.25), tb = y + h * 1.02; ctx.beginPath(); ctx.moveTo(tx, tb - th); ctx.lineTo(tx + th * 0.16, tb); ctx.lineTo(tx - th * 0.16, tb); ctx.closePath(); ctx.fill(); } }
        break;
      }
      case 'wetter': { // Sommergewitter: Wolkenbänke, Blitz, Regenstriche
        const schiefer = (L, a) => `oklch(${L} 0.025 255 / ${a == null ? 1 : a})`;
        himmel(schiefer(hell ? 0.4 : 0.16), schiefer(hell ? 0.2 : 0.07));
        for (let i = 0; i < 7; i++) { ctx.fillStyle = rad(x + w * zufall(), y + h * (0.1 + zufall() * 0.5), 0, h * (0.4 + zufall() * 0.4), [[0, schiefer(hell ? 0.55 : 0.32, 0.55)], [1, schiefer(0.2, 0)]]); ctx.fillRect(x, y, w, h); }
        if (v % 3 !== 2) { // Blitz mit Leuchten
          let bx = x + w * (0.25 + zufall() * 0.5), by = y; const pkt = [[bx, by]];
          while (by < y + h) { by += h * (0.06 + zufall() * 0.08); bx += (zufall() - 0.5) * w * 0.12; pkt.push([bx, by]); }
          for (const [lw, a] of [[18, 0.12], [8, 0.3], [2.5, 1]]) { ctx.strokeStyle = a === 1 ? 'rgba(255,255,245,1)' : c(0.95, 0.15, a); ctx.lineWidth = lw; ctx.lineJoin = 'miter'; ctx.beginPath(); pkt.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.stroke(); }
          ctx.fillStyle = rad(pkt[0][0], y + h * 0.15, 0, h * 0.8, [[0, c(0.95, 0.12, 0.35)], [1, c(0.9, 0.1, 0)]]); ctx.fillRect(x, y, w, h);
        } else { ctx.strokeStyle = schiefer(0.85, 0.35); ctx.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const rx = x + zufall() * w * 1.2, ry = y + zufall() * h, l = h * (0.05 + zufall() * 0.12); ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - l * 0.25, ry + l); ctx.stroke(); } }
        break;
      }
      case 'farbe': { // Electric Blue: Farbfelder, Lichtkanten
        himmel(c(hell ? 0.55 : 0.2, hell ? 0.2 : 0.12), c(hell ? 0.3 : 0.08, 0.14));
        const n = 2 + (v % 3);
        for (let i = 0; i < n; i++) { const fx = x + w * (0.08 + zufall() * 0.5), fw = w * (0.2 + zufall() * 0.35); ctx.fillStyle = lin(fx, 0, fx + fw, 0, [[0, c(0.5 + i * 0.1, 0.22, 0)], [0.5, c(0.6 + i * 0.1, 0.24, 0.75)], [1, c(0.5, 0.22, 0)]]); ctx.fillRect(fx, y, fw, h); }
        ctx.fillStyle = 'rgba(245,248,255,0.9)'; const ly = y + h * (0.3 + zufall() * 0.4); ctx.fillRect(x, ly, w, Math.max(1.5, h * 0.006));
        ctx.fillStyle = lin(0, ly - h * 0.2, 0, ly + h * 0.2, [[0, c(0.7, 0.2, 0)], [0.5, c(0.75, 0.22, 0.5)], [1, c(0.7, 0.2, 0)]]); ctx.fillRect(x, ly - h * 0.2, w, h * 0.4);
        break;
      }
      case 'duft': { // Zedernholz: Maserung, Stämme, Rauch
        himmel(c(hell ? 0.5 : 0.2, 0.07), c(hell ? 0.32 : 0.1, 0.06));
        if (v % 3 === 0) { // Stämme
          for (let i = 0; i < 9; i++) { const sx = x + w * zufall(), sw = w * (0.03 + zufall() * 0.08); ctx.fillStyle = lin(sx, 0, sx + sw, 0, [[0, c(0.18, 0.05)], [0.4, c(hell ? 0.5 : 0.3, 0.07)], [1, c(0.12, 0.04)]]); ctx.fillRect(sx, y, sw, h); }
          ctx.fillStyle = lin(0, y, 0, y + h, [[0, c(0.9, 0.05, 0.35)], [0.6, c(0.8, 0.05, 0)]]); ctx.fillRect(x, y, w, h);
        } else if (v % 3 === 1) { // Maserung
          ctx.lineWidth = 1.6;
          for (let i = 0; i < 42; i++) { ctx.strokeStyle = c(hell ? 0.3 : 0.45, 0.08, 0.35 + zufall() * 0.4); ctx.beginPath(); const by = y + h * i / 40, ph = zufall() * 6; for (let k = 0; k <= 50; k++) { const t = k / 50, px = x + w * t, py = by + Math.sin(t * 7 + ph) * h * 0.02 + Math.sin(t * 2.2 + i * 0.3) * h * 0.06; k ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); }
        } else { // Rauch
          ctx.fillStyle = c(0.08, 0.03); ctx.fillRect(x, y, w, h);
          for (let i = 0; i < 5; i++) { ctx.strokeStyle = c(0.85, 0.05, 0.12 + i * 0.05); ctx.lineWidth = 2 + i * 3; ctx.beginPath(); let px = x + w * (0.4 + zufall() * 0.2), py = y + h * 1.05; ctx.moveTo(px, py); for (let k = 0; k < 6; k++) { const nx = px + (zufall() - 0.5) * w * 0.4, ny = py - h * 0.22; ctx.bezierCurveTo(px + w * 0.15, py - h * 0.08, nx - w * 0.15, ny + h * 0.08, nx, ny); px = nx; py = ny; } ctx.stroke(); }
        }
        break;
      }
      case 'stadt': { // Kopenhagen: Giebelreihe, Hafenwasser, Spiegelung
        himmel(c(hell ? 0.88 : 0.22, hell ? 0.03 : 0.05), c(hell ? 0.76 : 0.34, 0.06));
        const wasser = y + h * (0.62 + (v % 2) * 0.08), töne = [20, 45, 75, 200, 10, 35];
        let hx = x - w * 0.05 * zufall();
        while (hx < x + w) { const hw = w * (0.08 + zufall() * 0.07), hh = h * (0.28 + zufall() * 0.2), t = töne[Math.floor(zufall() * töne.length)];
          const farbe = `oklch(${hell ? 0.68 : 0.4} 0.075 ${t})`; ctx.fillStyle = farbe;
          ctx.beginPath(); ctx.moveTo(hx, wasser); ctx.lineTo(hx, wasser - hh); ctx.lineTo(hx + hw / 2, wasser - hh - hw * 0.45); ctx.lineTo(hx + hw, wasser - hh); ctx.lineTo(hx + hw, wasser); ctx.closePath(); ctx.fill();
          ctx.fillStyle = hell ? 'rgba(30,30,35,0.35)' : 'rgba(255,214,150,0.9)';
          for (let r = 0; r < 3; r++) for (let q = 0; q < 2; q++) if (hell || zufall() < 0.6) ctx.fillRect(hx + hw * (0.24 + q * 0.36), wasser - hh + hh * (0.16 + r * 0.27), hw * 0.16, hh * 0.12);
          ctx.globalAlpha = 0.28; ctx.fillStyle = farbe; ctx.fillRect(hx, wasser, hw, hh * 0.7); ctx.globalAlpha = 1;
          hx += hw + 1; }
        ctx.fillStyle = lin(0, wasser, 0, y + h, [[0, `oklch(${hell ? 0.45 : 0.2} 0.04 230 / 0.82)`], [1, `oklch(${hell ? 0.3 : 0.1} 0.04 230 / 0.95)`]]); ctx.fillRect(x, wasser, w, y + h - wasser);
        ctx.fillStyle = 'rgba(255,255,255,0.25)'; for (let i = 0; i < 40; i++) ctx.fillRect(x + zufall() * w, wasser + zufall() * (y + h - wasser), w * (0.03 + zufall() * 0.08), 1.5);
        break;
      }
      case 'song': { // Midnight City: Lichtspuren, Fensterraster, Autobahn bei Nacht
        himmel(c(0.12, 0.05), c(hell ? 0.3 : 0.08, 0.1));
        if (v % 3 === 0) { ctx.fillStyle = c(0.08, 0.03); for (let i = 0; i < 9; i++) { const bx = x + w * i / 9, bh = h * (0.4 + zufall() * 0.55); ctx.fillRect(bx, y + h - bh, w / 9 - 3, bh); ctx.fillStyle = c(0.85, 0.15, 0.8); for (let k = 0; k < 14; k++) if (zufall() < 0.35) ctx.fillRect(bx + 4 + (k % 3) * (w / 30), y + h - bh + 8 + Math.floor(k / 3) * 14, 4, 6); ctx.fillStyle = c(0.08, 0.03); } }
        for (let i = 0; i < (v % 3 === 0 ? 3 : 7); i++) { const farb = i % 2 ? c(0.75, 0.2) : 'oklch(0.8 0.15 60)'; const by = y + h * (0.55 + zufall() * 0.4);
          for (const [lw, a] of [[10, 0.15], [3, 0.9]]) { ctx.strokeStyle = farb.replace(')', ` / ${a})`).replace('/ 1 /', '/'); ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(x - 10, by); ctx.bezierCurveTo(x + w * 0.3, by - h * 0.25 * zufall(), x + w * 0.6, y + h * 0.45, x + w + 10, y + h * (0.3 + zufall() * 0.3)); ctx.stroke(); } }
        break;
      }
      case 'jahreszeit': { // Frühling: Blüten, weiches Licht, Bokeh
        himmel(c(hell ? 0.9 : 0.42, hell ? 0.05 : 0.07), c(hell ? 0.78 : 0.24, 0.07));
        for (let i = 0; i < 12; i++) { const r = h * (0.04 + zufall() * 0.12); ctx.fillStyle = rad(x + w * zufall(), y + h * zufall(), 0, r, [[0, 'rgba(255,255,250,0.55)'], [1, 'rgba(255,255,250,0)']]); ctx.fillRect(x, y, w, h); }
        const n = 3 + (v % 3) * 2;
        for (let i = 0; i < n; i++) { const cx = x + w * (0.1 + zufall() * 0.8), cy = y + h * (0.15 + zufall() * 0.7), r = h * (0.08 + zufall() * 0.12), rot = zufall() * 6;
          for (let p = 0; p < 5; p++) { const a = rot + p * Math.PI * 2 / 5; ctx.fillStyle = `oklch(0.93 0.05 ${(H + 200) % 360} / 0.92)`; ctx.beginPath(); ctx.ellipse(cx + Math.cos(a) * r * 0.55, cy + Math.sin(a) * r * 0.55, r * 0.5, r * 0.34, a, 0, Math.PI * 2); ctx.fill(); }
          ctx.fillStyle = c(0.75, 0.14); ctx.beginPath(); ctx.arc(cx, cy, r * 0.16, 0, Math.PI * 2); ctx.fill(); }
        break;
      }
      case 'getraenk': { // Espresso: Crema von oben, Tasse, Bohnen, Dampf
        himmel(c(hell ? 0.52 : 0.14, 0.06), c(hell ? 0.36 : 0.08, 0.05));
        const cx = x + w * (0.35 + (v % 3) * 0.15), cy = y + h * 0.5, r = h * (0.55 + (v % 2) * 0.25);
        if (v % 4 !== 3) {
          ctx.fillStyle = 'rgba(244,240,232,0.95)'; ctx.beginPath(); ctx.arc(cx, cy, r * 1.0, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = rad(cx - r * 0.1, cy - r * 0.1, 0, r * 0.78, [[0, c(0.78, 0.09)], [0.6, c(0.6, 0.11)], [0.9, c(0.38, 0.08)], [1, c(0.25, 0.05)]]); ctx.beginPath(); ctx.arc(cx, cy, r * 0.78, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = c(0.85, 0.07, 0.6); ctx.lineWidth = 2; ctx.beginPath(); for (let k = 0; k < 200; k++) { const t = k / 200 * Math.PI * 6, rr = r * 0.7 * k / 200; const px = cx + Math.cos(t) * rr, py = cy + Math.sin(t) * rr; k ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke();
        } else { for (let i = 0; i < 14; i++) { const bx = x + w * zufall(), by = y + h * zufall(), br = h * 0.11, a = zufall() * 3; ctx.save(); ctx.translate(bx, by); ctx.rotate(a); ctx.fillStyle = rad(-br * 0.2, -br * 0.2, 0, br, [[0, c(0.5, 0.08)], [1, c(0.22, 0.05)]]); ctx.beginPath(); ctx.ellipse(0, 0, br, br * 0.68, 0, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = c(0.12, 0.03); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-br * 0.8, 0); ctx.quadraticCurveTo(0, br * 0.2, br * 0.8, 0); ctx.stroke(); ctx.restore(); } }
        break;
      }
      case 'wort': { // Aufbruch: Straße zum Horizont, Sonnenaufgang
        const hy = y + h * (0.48 + (v % 3) * 0.06);
        ctx.fillStyle = lin(0, y, 0, hy, [[0, c(hell ? 0.55 : 0.18, 0.06)], [1, `oklch(${hell ? 0.92 : 0.7} 0.12 60)`]]); ctx.fillRect(x, y, w, hy - y);
        ctx.fillStyle = rad(x + w * 0.5, hy, 0, h * 0.5, [[0, 'rgba(255,248,230,1)'], [0.12, 'oklch(0.9 0.12 70 / 0.9)'], [1, 'oklch(0.8 0.12 60 / 0)']]); ctx.fillRect(x, y, w, hy - y);
        ctx.fillStyle = lin(0, hy, 0, y + h, [[0, c(hell ? 0.4 : 0.2, 0.05)], [1, c(0.08, 0.03)]]); ctx.fillRect(x, hy, w, y + h - hy);
        if (v % 2 === 0) { const mx = x + w * (0.5 + ((v % 4) - 1) * 0.12); ctx.fillStyle = c(0.12, 0.03); ctx.beginPath(); ctx.moveTo(mx - 2, hy); ctx.lineTo(mx + 2, hy); ctx.lineTo(x + w * 0.85, y + h); ctx.lineTo(x + w * 0.15, y + h); ctx.closePath(); ctx.fill();
          ctx.fillStyle = 'rgba(255,245,220,0.9)'; for (let k = 0; k < 7; k++) { const t0 = Math.pow(k / 7, 2), t1 = Math.pow((k + 0.5) / 7, 2); ctx.beginPath(); ctx.moveTo(mx - 1 - t0 * w * 0.02, hy + t0 * (y + h - hy)); ctx.lineTo(mx + 1 + t0 * w * 0.02, hy + t0 * (y + h - hy)); ctx.lineTo(mx + 1 + t1 * w * 0.02, hy + t1 * (y + h - hy)); ctx.lineTo(mx - 1 - t1 * w * 0.02, hy + t1 * (y + h - hy)); ctx.closePath(); ctx.fill(); } }
        else { // Sonne steigt über Wasser, Spiegelung
          ctx.fillStyle = 'rgba(255,246,225,0.95)'; ctx.beginPath(); ctx.arc(x + w * (0.3 + 0.4 * zufall()), hy, h * 0.09, Math.PI, 0); ctx.fill();
          ctx.fillStyle = 'oklch(0.85 0.1 65 / 0.7)'; for (let k = 0; k < 16; k++) { const ry = hy + (y + h - hy) * (k / 16) ** 1.3 + 4, rw = w * (0.04 + 0.2 * (k / 16)); ctx.fillRect(x + w * 0.5 - rw / 2 + (zufall() - 0.5) * w * 0.05, ry, rw, 2); } }
        break;
      }
      default: break;
    }
    ctx.restore();
  }

  // Text in Zeilen umbrechen (feste Größe), Ergebnis: Zeilen
  function umbrechen(ctx, text, px, fam, maxW) {
    const worte = String(text).split(/\s+/).filter(Boolean), zeilen = [];
    let z = '';
    for (const w of worte) { const t = z ? z + ' ' + w : w; if (z && textBreite(ctx, t, px, fam) > maxW) { zeilen.push(z); z = w; } else z = t; }
    if (z) zeilen.push(z);
    return zeilen;
  }
  function titelZeichnen(ctx, kat, text, fmt, top, hoehe, innenW, ink, akzent) {
    const K = KATEGORIEN[kat], titel = K.gross ? GROSS(text) : String(text), fam = K.fam, tr = K.tr;
    const kompakt = fam === 'PAnton' || fam === 'PCond' || fam === 'PBric';
    const z = zweiZeilen(ctx, titel, fam, innenW, hoehe * (kompakt ? 1.0 : 0.78), hoehe * (kompakt ? 0.52 : 0.44), tr);
    const lh = z.px * (kompakt ? 0.92 : 1.08), block = lh * z.zeilen.length;
    let ty = top + (hoehe - block) / 2 + lh * (kompakt ? 0.84 : 0.8);
    for (const zl of z.zeilen) {
      const w = textBreite(ctx, zl, z.px, fam, tr), x = (fmt.w - w) / 2;
      if (K.neon) { // Leuchtschrift: Kontur mit Schein
        ctx.save(); ctx.font = font(z.px, fam); ctx.textBaseline = 'alphabetic';
        ctx.shadowColor = akzent; ctx.shadowBlur = z.px * 0.35; ctx.lineWidth = Math.max(2, z.px * 0.045); ctx.strokeStyle = akzent;
        let sx = x; for (const ch of zl) { ctx.strokeText(ch, sx, ty); sx += ctx.measureText(ch).width + tr * z.px; }
        ctx.shadowBlur = 0; ctx.lineWidth = Math.max(1, z.px * 0.016); ctx.strokeStyle = '#FFF4FB';
        sx = x; for (const ch of zl) { ctx.strokeText(ch, sx, ty); sx += ctx.measureText(ch).width + tr * z.px; }
        ctx.restore();
      } else schreib(ctx, zl, x, ty, z.px, fam, ink, { tracking: tr });
      ty += lh;
    }
  }
  function stilFilm(ctx, fmt, d) {
    const story = fmt.h > 1500, A = d.antworten, kat = KATEGORIEN[d.kategorie] ? d.kategorie : 'film';
    const bg = '#050506', ink = '#EEECE6';
    const akzent = katAkzent(kat, d), H = katTon(kat, d);
    ctx.fillStyle = bg; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const { band, kacheln } = filmKacheln(fmt);
    const bilder = d.bilder || [];
    kacheln.forEach(([x, y, w, h], i) => {
      const b = bilder[i];
      const ok = b && zeichneCover(ctx, b.bild || b, x, y, w, h, b.fokus);
      if (!ok) {
        if (kat === 'film') platzhalter(ctx, x, y, w, h, i, oklchZuHex(0.62, 0.17, H), seedAus(d) + i, d.nummern);
        else motiv(ctx, kat, x, y, w, h, i, H, seedAus(d) + i * 7 + kat.length);
        if (d.nummern && kat !== 'film') schreib(ctx, String(i + 1).padStart(2, '0'), x + 22, y + 40, 20, F.monoB, 'rgba(255,255,255,0.6)');
      }
      farbLook(ctx, x, y, w, h, d.lookFarbe || akzent, ok ? d.look : 0);
    });
    const [, bt, , bh] = band;
    ctx.fillStyle = bg; ctx.fillRect(0, bt, fmt.w, bh);
    // Band: Kicker, Titel, Begründung, Abspann, Fuß; als Block senkrecht zentriert
    const mx = story ? 90 : 84, innenW = fmt.w - 2 * mx;
    const kopfPx = story ? 19 : 16, titelH = story ? 136 : 100, bpx = story ? 25 : 20, fPx = story ? 20 : 17;
    const luft = story ? [22, 30, 28, 44] : [14, 18, 18, 30];
    const grund = (d.gruende || {})[kat];
    let gpx = story ? 36 : 29, gz = [];
    if (grund) { gz = umbrechen(ctx, grund, gpx, F.serifIt, innenW); while (gz.length > 2 && gpx > 18) { gpx -= 1; gz = umbrechen(ctx, grund, gpx, F.serifIt, innenW); } }
    const grundH = gz.length ? gpx * 1.18 * gz.length : 0;
    const andere = FRAGEN.filter(q => q.key !== kat).map(q => [q.key === 'wort' ? 'WORT ' + d.jahr : GROSS(q.label), GROSS(A[q.key])]);
    const zeilen = [andere.slice(0, 3), andere.slice(3, 6), andere.slice(6, 9)];
    const billH = bpx * 1.12 * 3;
    const nPx = story ? 15 : 13, nachweis = String(d.fotoNachweis || '').trim();
    const gesamt = kopfPx + luft[0] + titelH + luft[1] + grundH + (grundH ? luft[2] : 0) + billH + luft[3] + fPx + (nachweis ? nPx * 2.2 : 0);
    let y = bt + (bh - gesamt) / 2 + kopfPx * 0.8;
    const kick = K_KICK(kat, d), kw = textBreite(ctx, kick, kopfPx, F.ib, 0.3);
    ctx.globalAlpha = 0.85; schreib(ctx, kick, (fmt.w - kw) / 2, y, kopfPx, F.ib, akzent, { tracking: 0.3 }); ctx.globalAlpha = 1;
    const titelTop = y + luft[0] - kopfPx * 0.2;
    if (d.logo && kat === 'film') {
      const L = logoAufSchwarz(d.logo), lw = L.naturalWidth || L.width, lhh = L.naturalHeight || L.height;
      const s = Math.min(innenW * 0.86 / lw, titelH / lhh), w = lw * s, h = lhh * s;
      ctx.save(); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(L, (fmt.w - w) / 2, titelTop + (titelH - h) / 2, w, h); ctx.restore();
    } else titelZeichnen(ctx, kat, A[kat], fmt, titelTop, titelH, innenW, ink, akzent);
    y = titelTop + titelH + luft[1];
    // Begründung der KI, wörtlich, höchstens zwei Zeilen
    if (gz.length) {
      ctx.globalAlpha = 0.92;
      gz.forEach((z, i) => { const w = textBreite(ctx, z, gpx, F.serifIt); schreib(ctx, z, (fmt.w - w) / 2, y + gpx * 0.8 + i * gpx * 1.18, gpx, F.serifIt, ink); });
      ctx.globalAlpha = 1; y += grundH + luft[2];
    }
    // Abspann: alle übrigen Antworten
    billing(ctx, zeilen, fmt.w / 2, y + bpx * 0.85, innenW, bpx, ink);
    const fussY = y + billH + luft[3] + fPx * 0.4;
    ctx.globalAlpha = 0.6;
    schreib(ctx, 'frag ' + d.ki + ': wer bin ich?', mx, fussY, fPx, F.ir, ink);
    if (d.handle) schreib(ctx, d.handle, fmt.w - mx, fussY, fPx, F.ib, ink, { align: 'right' });
    if (nachweis) { // Bildnachweis klein unter dem Fuß
      ctx.globalAlpha = 0.45;
      const npx = passend(ctx, nachweis, F.ir, innenW, nPx, 9), nw = textBreite(ctx, nachweis, npx, F.ir);
      schreib(ctx, nachweis, (fmt.w - nw) / 2, fussY + nPx * 2.1, npx, F.ir, ink);
    }
    ctx.globalAlpha = 1;
    rauschen(ctx, fmt.w, fmt.h, 0.045, seedAus(d));
  }

  // ---------- Text in Zeilen, Größe schrumpft bis minPx; was dann nicht passt, endet mit „…“ ----------
  function passendUmbrechen(ctx, text, fam, maxW, px, minPx, maxZeilen) {
    let z = umbrechen(ctx, text, px, fam, maxW);
    while (z.length > maxZeilen && px > minPx) { px -= 1; z = umbrechen(ctx, text, px, fam, maxW); }
    if (z.length > maxZeilen) { z = z.slice(0, maxZeilen - 1).concat([kuerzen(ctx, z.slice(maxZeilen - 1).join(' '), px, fam, maxW)]); }
    return { zeilen: z, px };
  }
  function kuerzen(ctx, t, px, fam, maxW) {
    if (textBreite(ctx, t, px, fam) <= maxW) return t;
    while (t && textBreite(ctx, t + ' …', px, fam) > maxW) t = t.slice(0, -1);
    return t.replace(/[ ,;:.]+$/, '') + ' …';
  }
  function inAnfuehrung(t) { return /[„“”"‚«»]/.test(t) ? t : '„' + t + '“'; }

  // ---------- Warum-Bild (Story): Antwort, Begründung, Erklärung, Zitat ----------
  function stilWarum(ctx, fmt, d) {
    const kat = KATEGORIEN[d.kategorie] ? d.kategorie : 'film', ink = '#F4EFE6';
    dunklerGrund(ctx, fmt, d);
    const mx = 90, innenW = fmt.w - 2 * mx, story = fmt.h > 1500;
    const top = story ? 330 : 76, unten = fmt.h - (story ? 340 : 52);
    const frage = FRAGEN.find(q => q.key === kat);
    const kopf = d.lang === 'en' ? 'WHY ' + K_KICK(kat, d).replace(/ ACCORDING TO .*$/, '') + '?' : 'WARUM ' + K_KICK(kat, d).replace(/ LAUT .*$/, '') + '?';
    schreib(ctx, kopf, fmt.w / 2, top, passend(ctx, kopf, F.billB, innenW, 30, 18, 0.2), F.billB, ink, { tracking: 0.2, align: 'center' });
    if (d.beispiel) { ctx.globalAlpha = 0.8; schreib(ctx, beispielText(d), fmt.w / 2, top + 32, 20, F.billB, ink, { tracking: 0.2, align: 'center' }); ctx.globalAlpha = 1; }
    // erst messen, dann senkrecht zentriert zeichnen
    const teile = [];
    const K = KATEGORIEN[kat], titel = K.gross ? GROSS(d.antworten[kat]) : d.antworten[kat];
    const tpx = passend(ctx, titel, K.fam, innenW * 0.96, 150, 20, K.tr);
    teile.push({ zeilen: [titel], px: tpx, fam: K.fam, lh: 1, a: 1, tr: K.tr, vor: tpx * 0.9, nach: 40 });
    const g = (d.gruende || {})[kat], e = (d.erklaerungen || {})[kat], m = (d.momente || {})[kat];
    if (g) { const q = passendUmbrechen(ctx, g, F.serifIt, innenW * 0.94, story ? 44 : 38, 30, 4); teile.push({ ...q, fam: F.serifIt, lh: 1.2, a: 1, vor: q.px * 1.1, nach: q.px * 0.4 }); }
    if (e) { const q = passendUmbrechen(ctx, e, F.ir, innenW * 0.94, story ? 34 : 30, 28, story ? 9 : 6); teile.push({ ...q, fam: F.ir, lh: 1.42, a: 0.92, vor: q.px * 1.1, nach: q.px * 0.4 }); }
    if (m) { const q = passendUmbrechen(ctx, m, F.serifIt, innenW * 0.86, story ? 40 : 34, 30, 4); teile.push({ zeilen: ['“'], px: 110, fam: F.serifIt, lh: 1, a: 0.59, vor: 150, nach: 0 }); teile.push({ ...q, fam: F.serifIt, lh: 1.22, a: 0.92, vor: q.px * 0.8, nach: 0 }); }
    let h = 0; for (const t of teile) h += t.vor + t.px * t.lh * (t.zeilen.length - 1) + t.nach;
    let y = top + 60 + Math.max(0, (unten - top - 140 - h) / 2);
    for (const t of teile) {
      y += t.vor; ctx.globalAlpha = t.a;
      t.zeilen.forEach((z, i) => schreib(ctx, z, fmt.w / 2, y + i * t.px * t.lh, t.px, t.fam, ink, { align: 'center', tracking: t.tr || 0 }));
      y += t.px * t.lh * (t.zeilen.length - 1) + t.nach; ctx.globalAlpha = 1;
    }
    fussFoto(ctx, fmt, d, mx, unten, story ? 24 : 22, ink);
    rauschen(ctx, fmt.w, fmt.h, 0.025, seedAus(d) + 11);
  }
  // ---------- Belege (Feed): woran die KI das festmacht ----------
  function stilBelege(ctx, fmt, d) {
    const ink = '#F4EFE6';
    dunklerGrund(ctx, fmt, d);
    const mx = 90, innenW = fmt.w - 2 * mx, story = fmt.h > 1500;
    const top = story ? 330 : 76, unten = fmt.h - (story ? 340 : 52);
    const kopf = d.lang === 'en' ? 'HOW ' + GROSS(d.ki) + ' GOT THERE' : 'WORAN ' + GROSS(d.ki) + ' DAS FESTMACHT';
    schreib(ctx, kopf, fmt.w / 2, top, passend(ctx, kopf, F.billB, innenW, 30, 18, 0.2), F.billB, ink, { tracking: 0.2, align: 'center' });
    if (d.beispiel) { ctx.globalAlpha = 0.8; schreib(ctx, beispielText(d), fmt.w / 2, top + 32, 20, F.billB, ink, { tracking: 0.2, align: 'center' }); ctx.globalAlpha = 1; }
    const y0 = top + 56, y1 = unten - 50, rh = (y1 - y0) / FRAGEN.length;
    FRAGEN.forEach((q, i) => {
      const y = y0 + i * rh, lab = castLabel(q, d);
      ctx.globalAlpha = 0.67; const lw = schreib(ctx, lab, mx, y + 34, 22, F.billB, ink, { tracking: 0.08 });
      ctx.globalAlpha = 1; schreib(ctx, GROSS(d.antworten[q.key]), mx + lw + 14, y + 34, 34, F.bill, ink, { tracking: 0.01 });
      const m = (d.momente || {})[q.key], text = m ? inAnfuehrung(m) : (d.gruende || {})[q.key];
      if (text) {
        const t = passendUmbrechen(ctx, text, F.serifIt, innenW, 28, 26, 2);
        ctx.globalAlpha = 0.86; t.zeilen.forEach((z, j) => schreib(ctx, z, mx, y + 34 + (j + 1) * t.px * 1.15, t.px, F.serifIt, ink)); ctx.globalAlpha = 1;
      }
    });
    fussFoto(ctx, fmt, d, mx, unten, 22, ink);
    rauschen(ctx, fmt.w, fmt.h, 0.025, seedAus(d) + 12);
  }
  function dunklerGrund(ctx, fmt, d) {
    ctx.fillStyle = '#101013'; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const b = (d.bilder || [])[0];
    if (b) {
      ctx.save(); ctx.filter = 'blur(48px)';
      zeichneCover(ctx, b.bild || b, 0, 0, fmt.w, fmt.h, b.fokus);
      ctx.restore(); ctx.fillStyle = 'rgba(10,10,12,0.78)'; ctx.fillRect(0, 0, fmt.w, fmt.h);
    }
  }
  function fussFoto(ctx, fmt, d, mx, unten, px, ink) {
    ctx.globalAlpha = 0.72; schreib(ctx, fussText(d), mx, unten, px, F.billB, ink, { tracking: 0.08 });
    ctx.globalAlpha = 1; if (d.handle) schreib(ctx, GROSS(d.handle), fmt.w - mx, unten, px, F.billB, ink, { align: 'right', tracking: 0.08 });
  }

  // ---------- Stil Foto: ein Bild vollflächig, Text darüber ----------
  // d.bilder[0] ist das Foto (Upload oder freie Lizenz). Ohne Foto: eigenes Motiv der Kategorie.
  function stilFoto(ctx, fmt, d) {
    const story = fmt.h > 1500, A = d.antworten, kat = KATEGORIEN[d.kategorie] ? d.kategorie : 'film';
    const ink = '#F4EFE6', akzent = katAkzent(kat, d), H = katTon(kat, d);
    ctx.fillStyle = '#050506'; ctx.fillRect(0, 0, fmt.w, fmt.h);
    const b = (d.bilder || [])[0];
    if (!(b && zeichneCover(ctx, b.bild || b, 0, 0, fmt.w, fmt.h, b.fokus))) motiv(ctx, kat, 0, 0, fmt.w, fmt.h, 1, H, seedAus(d) + kat.length);
    // Abdunkeln: oben leicht für den Kicker, unten kräftig für den Textblock
    const g = ctx.createLinearGradient(0, 0, 0, fmt.h);
    [[0, 0.42], [0.18, 0], [0.5, 0], [0.74, 0.62], [1, 0.86]].forEach(([o, a]) => g.addColorStop(o, `rgba(0,0,0,${a})`));
    ctx.fillStyle = g; ctx.fillRect(0, 0, fmt.w, fmt.h);
    // One column, 90 px in: inside the 3:4 profile-grid crop. Same values as scripts/poster.py.
    const mx = 90, innenW = fmt.w - 2 * mx;
    const top = story ? 330 : 76, unten = fmt.h - (story ? 340 : 52);
    const kopfPx = story ? 32 : 30, fPx = story ? 24 : 22, bpx = story ? 32 : 30;
    // Layout first (measuring only), so the photo can be darkened where the text will sit.
    // Die Besetzung: alle zehn Antworten in fester Reihenfolge, die aktuelle hell
    const alle = FRAGEN.map(q => [castLabel(q, d), GROSS(A[q.key]), q.key !== kat]);
    const zeilen = [alle.slice(0, 4), alle.slice(4, 7), alle.slice(7)];
    const billY = unten - fPx * 2.2 - bpx * 1.25 * 2;
    const grund = (d.gruende || {})[kat];
    let y = billY - bpx * 1.9;
    // Zitat und Erklärung (wie scripts/poster.py): Story mit Erklärung + Zitat, Feed nur ein kurzes Zitat.
    // Wird die Story zu voll (Titel oberhalb von 42 % der Höhe), wandern beide auf das Warum-Bild.
    const plan = (mitDetails) => {
      let yy = y; const out = {};
      const mom = (d.momente || {})[kat], erk = story ? (d.erklaerungen || {})[kat] : '';
      if (mom && mitDetails && story) {
        const q = passendUmbrechen(ctx, mom, F.serifIt, innenW * 0.86, 36, 30, 3);
        out.zitat = { ...q, y: yy }; yy -= q.px * 1.22 * (q.zeilen.length - 1);
        out.zeichen = yy - q.px * 0.82 - 10; yy = out.zeichen - 78 - 14;
      } else if (mom && !story) {
        const q = passendUmbrechen(ctx, inAnfuehrung(mom), F.serifIt, innenW * 0.9, 30, 26, 99);
        if (q.zeilen.length <= 2) { out.zitat = { ...q, y: yy }; yy -= q.px * 1.2 * q.zeilen.length + q.px * 0.5; }
      }
      if (erk && mitDetails) {
        const e = passendUmbrechen(ctx, erk, F.ir, innenW * 0.92, 31, 27, 5);
        yy -= e.px * 0.4; out.erkl = { ...e, y: yy }; yy -= e.px * 1.42 * e.zeilen.length + e.px * 0.5;
      }
      if (grund) {
        const g = passendUmbrechen(ctx, grund, F.serifIt, innenW * 0.92, story ? 44 : 38, 26, 3);
        out.grund = { ...g, y: yy }; yy -= g.px * 1.2 * g.zeilen.length + g.px * 0.55;
      }
      out.y = yy; return out;
    };
    const titelH0 = (story && ((d.momente || {})[kat] || (d.erklaerungen || {})[kat])) ? 200 : story ? 230 : 190;
    let L = plan(true);
    if (story && L.y - titelH0 < fmt.h * 0.42) L = plan(false);
    d.__geteilt = story && !L.erkl && !!((d.erklaerungen || {})[kat] || (d.momente || {})[kat]);
    y = L.y;
    const titelH = (L.erkl || (story && L.zitat)) ? 200 : story ? 230 : 190;
    // Readability floor: the brightest 10 % of the photo behind the text may reach luma 0.42
    // (label 0.5). Brighter photos get a soft extra scrim in that band only.
    lesbar(ctx, fmt, mx, y - titelH - 20, fmt.h, 0.42);
    lesbar(ctx, fmt, mx, top - kopfPx * 1.1, top + kopfPx * 0.3, 0.5);
    // Kicker oben
    const kick = K_KICK(kat, d), kpx = passend(ctx, kick, F.billB, innenW, kopfPx, 16, 0.2);
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 12;
    ctx.globalAlpha = 0.96; schreib(ctx, kick, fmt.w / 2, top, kpx, F.billB, ink, { tracking: 0.2, align: 'center' }); ctx.globalAlpha = 1;
    // Fuß unten, in der Schrift des Posters
    ctx.globalAlpha = 0.72; schreib(ctx, fussText(d), mx, unten, fPx, F.billB, ink, { tracking: 0.08 });
    ctx.globalAlpha = 1; if (d.handle) schreib(ctx, GROSS(d.handle), fmt.w - mx, unten, fPx, F.billB, ink, { align: 'right', tracking: 0.08 });
    billing(ctx, zeilen, fmt.w / 2, billY, innenW, bpx, ink, { lblS: 0.58, luft: 0.75, lh: 1.25, trL: 0.06, trV: 0.01, abst: 0.22 });
    if (L.grund) L.grund.zeilen.slice().reverse().forEach((z, i) => schreib(ctx, z, fmt.w / 2, L.grund.y - i * L.grund.px * 1.2, L.grund.px, F.serifIt, ink, { align: 'center' }));
    if (L.erkl) { ctx.globalAlpha = 0.91; L.erkl.zeilen.slice().reverse().forEach((z, i) => schreib(ctx, z, fmt.w / 2, L.erkl.y - i * L.erkl.px * 1.42, L.erkl.px, F.ir, ink, { align: 'center' })); ctx.globalAlpha = 1; }
    if (L.zitat) {
      ctx.globalAlpha = story ? 0.92 : 0.84;
      L.zitat.zeilen.slice().reverse().forEach((z, i) => schreib(ctx, z, fmt.w / 2, L.zitat.y - i * L.zitat.px * (story ? 1.22 : 1.2), L.zitat.px, F.serifIt, ink, { align: 'center' }));
      if (L.zeichen) { ctx.globalAlpha = 0.59; schreib(ctx, '“', fmt.w / 2, L.zeichen + 78, 110, F.serifIt, ink, { align: 'center' }); }
      ctx.globalAlpha = 1;
    }
    if (d.beispiel) { ctx.globalAlpha = 0.8; schreib(ctx, beispielText(d), fmt.w / 2, top + kopfPx * 1.25, 20, F.billB, ink, { tracking: 0.2, align: 'center' }); ctx.globalAlpha = 1; }
    ctx.restore();
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 40;
    titelZeichnen(ctx, kat, A[kat], fmt, y - titelH, titelH, innenW * 0.96, ink, akzent);
    ctx.restore();
    const typ = (d.archetypen || {})[kat];
    if (typ) { ctx.globalAlpha = 0.82; schreib(ctx, GROSS((d.lang === 'en' ? 'Type: ' : 'Typ: ') + typ), fmt.w / 2, y - titelH - 18, story ? 24 : 22, F.billB, ink, { tracking: 0.14, align: 'center' }); ctx.globalAlpha = 1; }
    // Bildnachweis senkrecht am rechten Rand, von der Fußzeile nach oben, 52 px vom Rand:
    // so schneidet ihn das 3:4-Profilraster nicht ab (CC BY / BY-SA verlangen ihn)
    const nachweis = String(d.fotoNachweis || '').trim();
    if (nachweis) {
      const npx = passend(ctx, nachweis, F.bill, fmt.h * 0.45, story ? 18 : 17, 13);
      ctx.save(); ctx.translate(fmt.w - 52 + npx * 0.35, unten); ctx.rotate(-Math.PI / 2);
      ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = 6; ctx.globalAlpha = 0.75;
      schreib(ctx, nachweis, 0, 0, npx, F.bill, ink, { tracking: 0.03 });
      ctx.restore();
    }
    rauschen(ctx, fmt.w, fmt.h, 0.025, seedAus(d));
  }
  // 90th-percentile luma (0-1) of rows y0..y1 inside the text column; then darken that band
  // with soft edges until it is at most `grenze`. A canvas tainted by a cross-origin photo
  // cannot be read: then the fixed gradient alone has to do.
  function lesbar(ctx, fmt, mx, y0, y1, grenze) {
    y0 = Math.max(0, Math.floor(y0)); y1 = Math.min(fmt.h, Math.ceil(y1));
    if (y1 - y0 < 2) return;
    const s = ctx.canvas.width / fmt.w;
    const p90 = () => {
      let px;
      try { px = ctx.getImageData(Math.round(mx * s), Math.round(y0 * s), Math.round((fmt.w - 2 * mx) * s), Math.round((y1 - y0) * s)).data; }
      catch (e) { return 0; }
      const hist = new Uint32Array(256); let n = 0;
      for (let i = 0; i < px.length; i += 16) { hist[Math.round(0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2])]++; n++; }
      let acc = 0; for (let v = 255; v >= 0; v--) { acc += hist[v]; if (acc >= n * 0.1) return v / 255; } return 0;
    };
    const feder = 220;
    for (let i = 0; i < 3; i++) {
      const l = p90(); if (l <= grenze) return;
      const a = 1 - Math.max(0.35, grenze / l * 0.97);
      const g = ctx.createLinearGradient(0, y0 - 10 - feder, 0, y1 + feder);
      const h = y1 + feder - (y0 - 10 - feder);
      g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(feder / h, `rgba(0,0,0,${a})`);
      g.addColorStop(Math.min(1, (h - feder) / h), `rgba(0,0,0,${a})`); g.addColorStop(1, y1 >= fmt.h ? `rgba(0,0,0,${a})` : 'rgba(0,0,0,0)');
      ctx.fillStyle = g; ctx.fillRect(0, Math.max(0, y0 - 10 - feder), fmt.w, Math.min(fmt.h, y1 + feder) - Math.max(0, y0 - 10 - feder));
    }
  }
  function K_KICK(kat, d) {
    if (d.lang === 'en') return (kat === 'wort' ? 'MY WORD FOR ' + d.jahr : 'MY ' + EN_LABEL[kat]) + ' ACCORDING TO ' + GROSS(d.ki);
    return (kat === 'wort' ? 'MEIN WORT FÜR ' + d.jahr + ' LAUT CHATGPT' : KATEGORIEN[kat].kicker).replace('CHATGPT', GROSS(d.ki));
  }
  // Englisch für die Stile Foto, Warum und Belege (d.lang === 'en'); Deutsch bleibt unverändert
  const EN_LABEL = { film: 'FILM', tier: 'ANIMAL', wetter: 'WEATHER', farbe: 'COLOUR', duft: 'SCENT', stadt: 'CITY', song: 'SONG', jahreszeit: 'SEASON', getraenk: 'DRINK', wort: 'WORD' };
  const castLabel = (q, d) => q.key === 'wort' ? (d.lang === 'en' ? 'WORD ' : 'WORT ') + d.jahr : (d.lang === 'en' ? EN_LABEL[q.key] : GROSS(q.label));
  const fussText = d => GROSS((d.lang === 'en' ? 'ask ' + d.ki + ': who am I?' : 'frag ' + d.ki + ': wer bin ich?') + (d.seite ? ' · ' + d.seite : ''));
  const beispielText = d => d.lang === 'en' ? 'FICTIONAL EXAMPLE' : 'FIKTIVES BEISPIEL';

  // ---------- Öffentliche API ----------
  const STILE = { foto: stilFoto, karte: stilKarte, beleg: stilBeleg, kino: stilKino, stapel: stilStapel, film: stilFilm, warum: stilWarum, belege: stilBelege };

  // Kanonische (englische) Schlüssel aus daten.js → Schlüssel der Engine
  const VON_KANON = { film: 'film', animal: 'tier', weather: 'wetter', colour: 'farbe', scent: 'duft', city: 'stadt', song: 'song', season: 'jahreszeit', drink: 'getraenk', word: 'wort' };
  function normalisiere(eingabe) {
    const e = eingabe || {};
    const D = window.WerBinIchDaten;
    // Toleranter Leser: flach oder verschachtelt, deutsch oder englisch, Text mit JSON, Code-Zäune
    const p = D ? D.parse(e) : { answers: {}, reasons: {}, explanations: {}, moments: {} };
    const umbenennen = o => { const r = {}; for (const k in o) if (VON_KANON[k]) r[VON_KANON[k]] = o[k]; return r; };
    const roh = umbenennen(p.answers);
    const a = {};
    // „GoodWillHunting“ → „Good Will Hunting“ (manche KIs pressen Titel zusammen)
    for (const q of FRAGEN) a[q.key] = String(roh[q.key] || '').trim() || '?';
    for (const k of ['film', 'song']) if (!/\s/.test(a[k]) && /[a-zäöü][A-ZÄÖÜ][a-zäöü]{2}/.test(a[k]) && a[k].length > 9) a[k] = a[k].replace(/([a-zäöüß])([A-ZÄÖÜ])/g, '$1 $2');
    const jetzt = new Date();
    const zitateAn = e.zitate !== false && p.quotes !== false;
    const momente = {};
    if (zitateAn) { const m = umbenennen(p.moments), frei = e.zitateFrei || null; for (const k in m) if (!frei || frei[k] !== false) momente[k] = D.shorten(m[k]); }
    return {
      antworten: a,
      ki: String(e.ki || p.ki || 'ChatGPT').trim().slice(0, 40) || 'ChatGPT',
      handle: String(e.handle || p.handle || '').trim(),
      cta: (e.cta || '').trim(),
      jahr: e.jahr || p.year || jetzt.getFullYear(),
      datum: e.datum || jetzt.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' }),
      farbe: /^#[0-9a-fA-F]{6}$/.test(e.farbeHex || '') ? e.farbeHex.toUpperCase() : /^#[0-9a-fA-F]{6}$/.test(p.colour_hex || '') ? p.colour_hex : farbeAusWort(a.farbe),
      // nur Stil Film: vorab geladene Bilder (6 Kacheln), Logo, Titelschrift
      bilder: Array.isArray(e.bilder) ? e.bilder : [],
      logo: e.logo || null,
      titelSchrift: e.titelSchrift === 'schmal' ? 'schmal' : 'weit',
      fotoNachweis: String(e.fotoNachweis || '').slice(0, 220),
      lang: e.lang === 'en' || (e.lang == null && p.lang === 'en' && Object.keys(p.answers).length > 0) ? 'en' : 'de',
      seite: String(e.seite || '').slice(0, 60),
      look: e.look == null ? 0.3 : Math.max(0, Math.min(1, +e.look || 0)),
      lookFarbe: /^#[0-9a-fA-F]{6}$/.test(e.lookFarbe || '') ? e.lookFarbe : '',
      gruende: umbenennen(p.reasons),
      erklaerungen: umbenennen(p.explanations),
      momente,
      archetypen: p.archetypen ? umbenennen(Object.fromEntries(Object.entries(p.archetypen).map(([k, v]) => [D.kategorie(k) || k, v]))) : {},
      beispiel: !!p.example,
    };
  }

  function render(canvas, eingabe, opt) {
    opt = opt || {};
    const fmt = opt.folie != null ? FORMATE.feed : FORMATE[opt.format || 'story'];
    const sc = opt.scale || 1;
    canvas.width = fmt.w * sc; canvas.height = fmt.h * sc;
    const ctx = canvas.getContext('2d');
    ctx.setTransform(sc, 0, 0, sc, 0, 0);
    const d = normalisiere(eingabe);
    d.kategorie = opt.kategorie || 'film'; d.nummern = !!opt.nummern;
    if (opt.folie != null) stilFolie(ctx, FORMATE.feed, d, opt.folie);
    else STILE[opt.stil || 'stapel'](ctx, fmt, d);
    canvas.__geteilt = !!d.__geteilt;  // Story zu voll: Erklärung und Zitat stehen auf dem Warum-Bild
    // Körnung wurde in Grundmaßen erzeugt; bei scale>1 wird sie mitskaliert (bewusst weich)
    return canvas;
  }

  window.WrappedPoster = { FRAGEN, FORMATE, STILE: Object.keys(STILE), render, normalisiere, farbeAusWort, folieAnzahl, FILM_KACHELN, filmKachelBei, KATEGORIEN: Object.keys(KATEGORIEN) };
})();
