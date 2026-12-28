// Same-shape check for the lab's trilingual strings module (device-match-strings.js):
// STRINGS.en, STRINGS.fr and STRINGS.zh must carry every key and sub-key on all three sides,
// same kinds, same number of arguments for the message functions.
//   node tools/strings_shape.mjs <device-match-strings.js>
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const load = async (p) => await import(pathToFileURL(resolve(p)).href);
const M = await load(process.argv[2]);
const S = M.STRINGS || M.default?.STRINGS;
if (!S || !S.en || !S.fr || !S.zh) {
  console.error("STRINGS with en, fr and zh blocks not found");
  process.exit(1);
}
const bad = [];
(function walk(x, y, path) {
  const kx = typeof x, ky = typeof y;
  if (kx !== ky) return bad.push(`${path}: ${kx} vs ${ky}`);
  if (kx === "function") {
    if (x.length !== y.length) bad.push(`${path}: ${x.length} vs ${y.length} arguments`);
    return;
  }
  if (kx === "object" && x !== null) {
    for (const k of Object.keys(x)) k in y ? walk(x[k], y[k], `${path}.${k}`) : bad.push(`${path}.${k}: missing on the other side`);
    for (const k of Object.keys(y)) if (!(k in x)) bad.push(`${path}.${k}: not on the other side`);
  }
})(S.en, S.fr, "en vs fr");
(function walk(x, y, path) {
  const kx = typeof x, ky = typeof y;
  if (kx !== ky) return bad.push(`${path}: ${kx} vs ${ky}`);
  if (kx === "function") {
    if (x.length !== y.length) bad.push(`${path}: ${x.length} vs ${y.length} arguments`);
    return;
  }
  if (kx === "object" && x !== null) {
    for (const k of Object.keys(x)) k in y ? walk(x[k], y[k], `${path}.${k}`) : bad.push(`${path}.${k}: missing on the other side`);
    for (const k of Object.keys(y)) if (!(k in x)) bad.push(`${path}.${k}: not on the other side`);
  }
})(S.en, S.zh, "en vs zh");
console.log(bad.length ? bad.join("\n") : "same shape (en = fr = zh)");
process.exit(bad.length ? 1 : 0);
