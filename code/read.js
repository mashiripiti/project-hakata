/* The reading function in JavaScript, as used on the website. It prints the same line as lean/Reading.lean for each configuration of each candidate.
   node read.js table */
const fs = require("fs"), path = require("path"), P = f => fs.readFileSync(path.join(__dirname, "..", f), "utf8");
const CANDIDATES = JSON.parse(P("bank/candidates.json")), YESNO = JSON.parse(P("bank/binary.json"));
const FALLS = P("pool/falls.csv").trim().split("\n").slice(1).map(l => { const m = l.match(/^(\d+),([01]),([01]),([01]),([01]),([^,]+),(?:"(.*)"|(.*))$/); return { up: m.slice(2, 6).join(""), range: +m[1], name: m[6], meaning: m[7] ?? m[8] }; });
function answer(q, r) { const v = i => q.cuts[i].toLocaleString("en-US", { minimumFractionDigits: q.decimals, maximumFractionDigits: q.decimals }), w = q.words;
  return r === 1 ? `${v(0)}${w} or less` : r === 16 ? `More than ${v(14)}${w}` : `More than ${v(r - 2)}, up to ${v(r - 1)}${w}`; }
/* the range is found in the table of configurations; the Python implementation computes it as a weighted sum */
const fall = (place, raw) => FALLS.find(f => f.up === (place % 2 ? raw : [...raw].map(b => b === "1" ? "0" : "1").join("")));
const line = (name, text, answers, place, raw) => { const f = fall(place, raw); return [place, name, raw, f.range, `${text}: ${answers(f.range)}. The fall is ${f.name} (${f.meaning}).`].join("\t"); };
const number = (q, place, raw) => line(q.id, q.question, r => answer(q, r), place, raw), yesno = (i, place, raw) => line("Y" + i, YESNO[i - 1].question, r => `yes with probability ${2 * r - 1}/32`, place, raw);
if (process.argv[2] === "table") { const out = []; for (const p of [1, 2]) for (let b = 0; b < 16; b++) { const raw = b.toString(2).padStart(4, "0"); for (const q of CANDIDATES) out.push(number(q, p, raw)); YESNO.forEach((_, i) => out.push(yesno(i + 1, p, raw))); } fs.writeFileSync(1, out.join("\n") + "\n"); }
module.exports = { number, yesno, fall, answer };
