// Brücke für die Python-Tests: führt src/daten.js in Node aus. Eingabe JSON auf stdin, Ausgabe JSON auf stdout.
//   {"op": "parse", "inputs": [text, ...]}                      -> [parse(text), ...]
//   {"op": "result", "katalog": dir, "profiles": [{...}], "prev": [...]} -> [result(...), ...]
//   {"op": "profile", "inputs": [text, ...]}                    -> [parseProfile(text), ...]
//   {"op": "median", "inputs": [[profile, ...], ...]}           -> [medianProfile(...), ...]
//   {"op": "shorten", "inputs": [text, ...]} / {"op": "sensitive", ...}
const fs = require('fs'), path = require('path'), zlib = require('zlib');
globalThis.window = globalThis;
require(path.join(__dirname, '..', 'src', 'daten.js'));
const D = window.WerBinIchDaten;
const job = JSON.parse(fs.readFileSync(0, 'utf8'));
let out;
if (job.op === 'parse') out = job.inputs.map(t => D.parse(t));
else if (job.op === 'profile') out = job.inputs.map(t => D.parseProfile(t));
else if (job.op === 'median') out = job.inputs.map(ps => D.medianProfile(ps));
else if (job.op === 'shorten') out = job.inputs.map(t => D.shorten(t));
else if (job.op === 'sensitive') out = job.inputs.map(t => D.sensitive(t));
else if (job.op === 'result' || job.op === 'diff') {
  const man = JSON.parse(fs.readFileSync(path.join(job.katalog, 'manifest.json'), 'utf8')), kategorien = {};
  for (const c of Object.keys(man.kategorien)) kategorien[c] = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(job.katalog, man.kategorien[c].datei))).toString('utf8'));
  const kat = { version: man.version, kennung: man.kennung, kategorien };
  if (job.op === 'result') out = job.profiles.map((v, i) => D.result(kat, v, job.lang || 'de', (job.prev || [])[i] || null));
  else out = job.pairs.map(([a, b, erg]) => D.diff(kat, a, b, erg, job.lang || 'de'));
}
process.stdout.write(JSON.stringify(out));
