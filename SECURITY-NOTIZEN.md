# Sicherheits-Notizen (Annahmen, keine Prüfung)

Stand 14.12.2026. Das hier sind die Annahmen, mit denen die Web-Seite `web/` („Ein Prompt, ein Link“) gebaut wurde.
Es ist **keine** Sicherheitsprüfung. Eine unabhängige Prüfung folgt; sie soll genau diese Annahmen angreifen.

## Was die Seite ist

- Statische Dateien: `index.html`, `app.js`, `daten.js`, `engine.js`, `config.js`, `style.css`, `fonts.css`, Schriften,
  `fotos.json`, Katalog `katalog/v1/*.json.gz` + `manifest.json`. Kein Server-Code, kein Build, keine Cookies,
  kein localStorage in `web/` (der Profil-Speicher in `localStorage` gibt es nur im Offline-Werkzeug `poster.html`).
- Eingaben kommen aus vier Quellen: dem Hash der Adresse (`#v=1&…`), dem Feld „Antwort einfügen“, dem Feld „Mehr Text“,
  dem Freundes-Link im Vergleich. Dazu Antworten der Commons-API, wenn jemand „Fotos suchen“ drückt.

## Annahmen zur Angriffsfläche

1. **Der Hash ist fremd gesteuert.** Jede*r kann einen Link mit beliebigem Inhalt bauen und verschicken, auch eine KI,
   die per Prompt-Injection (z. B. aus einer Webseite im Chat) etwas anderes ausgibt als gewünscht.
   Annahme: Das Schlimmste, was ein Link auslösen kann, ist ein Poster mit fremdem Text. Dafür:
   - Werte gehen nur per `textContent`, `value`, `setAttribute('aria-label')` oder auf das Canvas, nie per `innerHTML`
     (grep über `web/*.js` findet kein `innerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `new Function`).
   - Jeder Wert wird auf 300 Zeichen gekürzt (KI-Name, Handle 40), das Profil muss genau 10 Ziffern 1–5 sein.
   - `decodeURIComponent` mit Rückfall bei kaputten %-Folgen, damit ein Link die Seite nicht abstürzen lässt.
   - Offen: Ein langer Link mit sehr vielen Schlüsseln wird vollständig in ein Objekt gelesen (nur der erste Wert
     je Schlüssel zählt). Annahme: Browser begrenzen die Adresslänge ohnehin (einige MB); nicht gemessen.
2. **Phishing über den Poster-Text.** Ein Link kann Text wie „Gib hier dein Passwort ein: …“ auf die Poster schreiben
   und eine fremde Adresse in `ki` oder einer Antwort unterbringen. Die Seite macht daraus keine klickbaren Links
   (Canvas und `textContent`). Annahme: Das Risiko ist gleich dem einer beliebigen Bild-Datei mit Text.
3. **Vergleich**: `#vs=1&a=…&b=…` verschachtelt zwei Links. Beide laufen durch denselben Leser; ein verschachtelter
   Vergleich im Vergleich wird abgelehnt (der innere Leser liefert dann keinen `daten`-Teil, nur `vergleich`).
   Annahme: Keine Rekursion über eine Ebene hinaus. Nicht formal geprüft.
4. **Prüfsumme `c=` ist kein Schutz.** FNV-1a 32 bit erkennt nur abgeschnittene oder verstümmelte Links, die die Seite
   selbst gebaut hat. Jede*r kann sie neu rechnen. Links der KI haben keine Prüfsumme; dort ist `ende=1` das
   Erkennungszeichen für „vollständig“. Ein abgeschnittener Link, dem zufällig genau `&ende=1` bleibt, gilt als ganz.
5. **Datenschutz der Antworten.** Annahme: Browser schicken den Teil hinter `#` nicht an den Server (gilt für HTTP;
   der Hash steht aber im Verlauf des Browsers, in Lesezeichen und in allem, womit der Link geteilt wird, z. B. im
   Chat der KI selbst und in Messenger-Vorschauen). `referrer` ist `no-referrer`, und der Hash ist nie Teil eines
   Referrers. Was die Seite selbst nachlädt:
   - eigene Dateien vom selben Host (Server-Logs sehen IP, Zeit, Dateiname; keine Antworten),
   - Fotos von `upload.wikimedia.org` (Wikimedia sieht IP und welches Foto, bei kuratierten Fotos also den
     Archetyp einer Kategorie, d. h. grob einen Teil des Ergebnisses),
   - nur nach Klick auf „Fotos suchen“: `commons.wikimedia.org/w/api.php` mit dem Antwortwort im Klartext.
   Die Seite sagt das im Fuß und unter dem Knopf.
6. **CSP** (Meta-Tag in `index.html`): `default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self';
   img-src 'self' blob: https://upload.wikimedia.org; connect-src 'self' https://commons.wikimedia.org;
   base-uri 'none'; form-action 'none'; object-src 'none'`. Kein `unsafe-inline`, kein `unsafe-eval`.
   Annahmen und Grenzen:
   - Als Meta-Tag wirkt sie nicht für `frame-ancestors` (Clickjacking) und nicht für `report-uri`; das bräuchte einen
     HTTP-Header des Hosts. GitHub Pages kann keine eigenen Header setzen.
   - `connect-src https://commons.wikimedia.org` erlaubt jede Anfrage an diesen Host, nicht nur die API.
   - `img-src blob:` wird für die erzeugten Bilder gebraucht (ZIP-Download über `URL.createObjectURL`).
   - Die Playwright-Tests zählen CSP-Verstöße der Seite (0 in Chromium und WebKit). Meldungen, die Playwright selbst
     beim Screenshot in WebKit auslöst (eigenes Stylesheet), werden im Test herausgefiltert.
7. **Commons-Antworten sind fremde Daten.** Autor und Lizenz kommen als HTML aus `extmetadata`. Sie werden mit einem
   Regex von Tags befreit, auf 80 Zeichen gekürzt und nur als Text/Canvas ausgegeben. Bild-URLs werden nur genommen,
   wenn sie mit `https://upload.wikimedia.org/` beginnen. Lizenz-Filter: CC0, Public Domain, CC BY, CC BY-SA
   (Regex auf `LicenseShortName`). Annahme: Commons-Metadaten können falsch sein; die Seite verlässt sich darauf.
8. **Canvas und CORS.** Fotos werden mit `crossOrigin="anonymous"` geladen; ohne CORS-Freigabe wäre das Canvas
   „tainted“ und `toBlob` schlüge fehl. `upload.wikimedia.org` sendet `Access-Control-Allow-Origin: *` (geprüft mit
   curl am 14.12.2026).
9. **Katalog-Integrität.** Die Katalog-Dateien werden mit SHA-256 gegen `manifest.json` geprüft. Annahme: Das schützt
   nur gegen kaputte Übertragung, nicht gegen einen kompromittierten Host (Manifest liegt daneben).
10. **„In ChatGPT öffnen“** baut `https://chatgpt.com/?q=<Prompt>`. Der Prompt enthält keine Nutzerdaten, nur die
    Seitenadresse. `window.open` mit `noopener,noreferrer`. Claude und Gemini bekommen nur die Startseite.
11. **Prompt-Injection gegen die KI des Nutzers** liegt außerhalb der Seite. Der Prompt verlangt, nichts Heikles zu
    nennen; ob die KI sich daran hält, kann die Seite nicht prüfen. Darum die Zitat-Prüfung mit Warnliste
    (Regex, erkennt nicht alles) und „Zitate weglassen“.
12. **Teilen.** `navigator.share({files, text})` gibt Bilder und Caption an das Betriebssystem; danach hat die Seite
    keine Kontrolle. Rückfall: ZIP ohne Kompression, im Browser gebaut, Download über Blob-URL.
13. **Selbst-Hosting.** Wer `web/` selbst hostet, verantwortet Header (HSTS, `frame-ancestors`, Cache) selbst.
    `config.js` ist die einzige Stelle, die angepasst werden muss (`seite`, optional `basis`).

## Bewusst nicht gemacht

- Keine eigene Sicherheitsprüfung (ausdrücklich so beauftragt).
- Kein Fuzzing des Link-Lesers über die Playwright-Fälle hinaus (abgeschnitten, HTML im Wert, Vergleich).
- Keine Messung, wie verschiedene Messenger lange Links mit `#` kürzen oder umschreiben.
