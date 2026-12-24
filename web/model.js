// The same model as src/cook/model.py. tests/test_cook.py checks that both give the same answers.
export const RULES = ['same', 'crop', 'test', 'sample']
const imul = Math.imul, { exp, log, sqrt, cos, max, min, PI } = Math
function rng(s) { s >>>= 0; const u = () => { s = s + 0x6D2B79F5 >>> 0; let t = imul(s ^ s >>> 15, s | 1); t = (t ^ t + imul(t ^ t >>> 7, t | 61)) >>> 0; return ((t ^ t >>> 14) >>> 0) / 4294967296 }; return { u, n: () => { const a = max(u(), 1e-12); return sqrt(-2 * log(a)) * cos(2 * PI * u()) } } }
export function load(c, i) {
  const r = rng(i * 7919 + 3), names = Object.keys(c.crops), k = Math.floor(r.u() * names.length), crop = c.crops[names[k]], v = c.variation, x = {}
  for (const w of ['lignin', 'xylan', 'cellulose', 'ash', 'moisture']) x[w] = max(.5, crop[w][0] + v * crop[w][1] * r.n())
  const slow = c.wet_slows * (x.moisture - 25) + c.ash_slows * (x.ash - 8); x.speed = crop.speed * exp(-slow + v * c.hidden * r.n()); x.seen = {}
  for (const w of ['moisture', 'ash', 'lignin']) x.seen[w] = x[w] + c.test_error[w] * r.n(); return { i, k, crop: names[k], ...x, noise: r.n() }
}
export const heat = (c, t) => 30 + (c.temperature - 30) * min(1, t / c.heat_up)
export function tables(c, last = 420) { const o = {}; for (const w in c.rate) { let s = 0; o[w] = [0]; for (let t = 0; t < last; t++) o[w].push(s += c.rate[w] * exp(-c.energy[w] / .008314 * (1 / (heat(c, t + .5) + 273.15) - 1 / 413.15))) } return o }
const parts = (T, x, v, t) => ['lignin', 'xylan', 'cellulose'].map(w => x[w] * exp(-v * T[w][t])), share = (T, x, v, t) => { const [l, y, z] = parts(T, x, v, t); return 100 * l / (l + y + z) }
export function ready(c, T, x, v) { let a = 0, b = T.lignin.length - 1; while (b - a > 1) { const m = a + b >> 1; if (share(T, x, v, m) > c.target) a = m; else b = m } return b }
export function cook(c, T, x, stop) {
  const [l, y, z] = parts(T, x, x.speed, stop); let free = 0, spoiled = 0
  for (let t = 0; t < stop; t++) { const keep = free * exp(-(T.spoil[t + 1] - T.spoil[t])); spoiled += free - keep; free = keep + x.xylan * (exp(-x.speed * T.xylan[t]) - exp(-x.speed * T.xylan[t + 1])) }
  const left = 100 * l / (l + y + z), d = left - c.target; return { stop, left, grade: d > c.band ? 'raw' : d < -c.band ? 'over' : 'good', fibre: 10 * (l + y + z), cellulose: 10 * z, xylan: 10 * free, spoiled: 10 * spoiled, lignin: 10 * (x.lignin - l), in: { l: l / x.lignin, y: y / x.xylan, z: z / x.cellulose } }
}
function solve(A, b) { const n = b.length, M = A.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(M[r][i]) > Math.abs(M[p][i])) p = r; [M[i], M[p]] = [M[p], M[i]]; for (let r = 0; r < n; r++) if (r !== i) { const f = M[r][i] / M[i][i]; M[r] = M[r].map((a, q) => a - f * M[i][q]) } } return M.map((r, i) => r[n] / r[i]) }
const row = x => [1, +(x.k === 1), +(x.k === 2), x.seen.moisture, x.seen.ash, x.seen.lignin], dot = (w, r) => w.reduce((s, a, i) => s + a * r[i], 0)
export function learn(c, T) {
  const old = Array.from({ length: c.train }, (_, i) => load(c, 10000 + i)), best = old.map(x => ready(c, T, x, x.speed)), mid = v => [...v].sort((a, b) => a - b)[v.length >> 1], X = old.map(row), y = old.map(x => log(x.speed)), J = X[0].map((_, i) => i)
  return { same: mid(best), crop: Object.keys(c.crops).map((_, k) => mid(best.filter((_, i) => old[i].k === k))), w: solve(J.map(i => J.map(j => X.reduce((s, p) => s + p[i] * p[j], 0))), J.map(i => X.reduce((s, p, q) => s + p[i] * y[q], 0))) }
}
export function stopTime(c, T, m, x, rule) {
  if (rule === 'same') return m.same; if (rule === 'crop') return m.crop[x.k]
  const guess = dot(m.w, row(x)), typical = c.crops[x.crop], known = { lignin: x.seen.lignin, xylan: typical.xylan[0], cellulose: typical.cellulose[0] }; if (rule === 'test') return ready(c, T, known, exp(guess))
  const at = c.heat_up + c.sample_at, got = share(T, x, x.speed, at) * (1 + c.sample_error * x.noise); let a = -2, b = 2; for (let i = 0; i < 40; i++) { const q = (a + b) / 2; if (share(T, known, exp(q), at) > got) a = q; else b = q }
  return max(at + c.lab_minutes, ready(c, T, known, exp(c.trust * a + (1 - c.trust) * guess)))
}
export function compare(c) { const T = tables(c), m = learn(c, T), xs = Array.from({ length: c.loads }, (_, i) => load(c, i + 1)), n = c.loads; return Object.fromEntries(RULES.map(r => { const g = xs.map(x => cook(c, T, x, stopTime(c, T, m, x, r))), p = k => 100 * g.filter(q => q.grade === k).length / n, a = k => g.reduce((s, q) => s + q[k], 0) / n; return [r, { good: p('good'), raw: p('raw'), over: p('over'), minutes: a('stop'), xylan: a('xylan'), cellulose: a('cellulose') }] })) }
