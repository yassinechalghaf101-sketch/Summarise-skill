(function () {
'use strict';

/* ---------------- DATA (injected by build.py from content.json) ---------------- */

const C = window.SOUQ_CONTENT || {};
const META = C.meta || {};
const LEVELS = Array.isArray(C.levels) ? C.levels : [];
const QUIZ = Array.isArray(C.quiz) ? C.quiz : [];
const W = C.widgets || {};
const STORE = String(META.storeKey || 'guide').replace(/[^a-z0-9_-]/gi, '-');

/* ---------------- HELPERS ---------------- */

const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function field(label, color, body, cls) {
  return `<div class="f ${cls || ''}"><div class="f-label"><i style="--c:var(--${color})"></i>${label}</div><div class="f-body">${body}</div></div>`;
}

function concept(c) {
  return `<article class="concept">
    <div class="c-head"><span class="c-tag">${c.tag}</span><h3>${c.h}</h3></div>
    <div class="fields">
      ${field('ELI5', 'lime', `<p>${c.eli5}</p>`, 'eli')}
      ${field('Analogy', 'violet', `<p>${c.analogy}</p>`)}
      ${field('Under the hood', 'sky', `<p>${c.hood}</p>`)}
      ${field('Where it breaks', 'coral', `<p>${c.breaks}</p>`, 'break')}
      ${field('Teach back', 'lime', `<p>${c.teach}</p>`, 'tb')}
    </div>
  </article>`;
}

function widgetShell(n, L) {
  const id = 'w' + n;
  let inner = '';
  switch (L.widget) {
    case 'kruskal':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="kNext">next edge →</button>
          <button class="btn sm" id="kRun">run all</button>
          <button class="btn sm" id="kReset">reset</button>
          <span class="mini" id="kCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Graph · accepted edges</h4><div id="kSvg"></div></div>
          <div class="panel"><h4>Sorted edges</h4><div id="kList" class="out"></div><div class="note good" id="kSum" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="kLog" aria-live="polite"></div>`;
      break;
    case 'euler':
      inner = `<div class="toolbar">
          <label class="mini">vertices V <input type="range" id="eV" min="3" max="20" value="${(W.euler || {}).v || 6}" style="width:120px"></label>
          <label class="mini">edges E <input type="range" id="eE" min="2" max="60" value="${(W.euler || {}).e || 11}" style="width:120px"></label>
          <span class="mini" id="eCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Counts</h4><div class="stack3">
            <div class="big" id="eVout">6<small>VERTICES</small></div>
            <div class="big" id="eEout">11<small>EDGES</small></div>
            <div class="big" id="eFout">7<small>FACES</small></div>
          </div><div class="out" id="eNote" style="margin-top:.8rem"></div></div>
          <div class="panel"><h4>Verdict</h4><div class="out" id="eVerdict"></div><div class="note" id="eHint" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="eLog" aria-live="polite"></div>`;
      break;
    case 'colour':
      inner = `<div class="toolbar">
          <span class="lbl">CLICK A VERTEX TO RECOLOUR</span>
          <button class="btn sm" id="cReset">reset colours</button>
          <span class="mini" id="cCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>C₅ + chord 0–2</h4><div id="cSvg"></div></div>
          <div class="panel"><h4>Verdict</h4><div class="out" id="cOut"></div><div class="note" id="cHint" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="cLog" aria-live="polite"></div>`;
      break;
    case 'poly':
      inner = `<div class="toolbar">
          <div class="seg" id="pFam" role="group" aria-label="Graph family">
            <button data-v="P" class="on">Pₙ</button><button data-v="T">Tree</button><button data-v="C">Cₙ</button><button data-v="K">Kₙ</button>
          </div>
          <label class="mini">n <input type="range" id="pN" min="2" max="8" value="4" style="width:110px"></label>
          <label class="mini">k <input type="range" id="pK" min="1" max="8" value="3" style="width:110px"></label>
          <span class="mini" id="pCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Formula</h4><div class="big" id="pFormula" style="font-size:1.1rem"></div><div class="out" id="pWork" style="margin-top:.7rem"></div></div>
          <div class="panel"><h4>Value</h4><div class="big" id="pValue"></div><div class="note" id="pVerdict" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="pLog" aria-live="polite"></div>`;
      break;
    case 'dijkstra':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="dNext">next step →</button>
          <button class="btn sm" id="dRun">run all</button>
          <button class="btn sm" id="dReset">reset</button>
          <span class="mini" id="dCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Distances / predecessors</h4><div class="scroll" id="dTable"></div></div>
          <div class="panel"><h4>Graph</h4><div id="dSvg"></div></div>
        </div>
        <div class="log" id="dLog" aria-live="polite"></div>`;
      break;
    case 'floyd':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="fNext">next pivot →</button>
          <button class="btn sm" id="fRun">run all</button>
          <button class="btn sm" id="fReset">reset</button>
          <span class="mini" id="fCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Distance D</h4><div class="scroll" id="fD"></div></div>
          <div class="panel"><h4>Predecessor Π</h4><div class="scroll" id="fP"></div></div>
        </div>
        <div class="out" id="fPath" style="margin-top:.6rem"></div>
        <div class="log" id="fLog" aria-live="polite"></div>`;
      break;
    case 'reorder':
      inner = `<div class="toolbar"><span class="lbl">DIJKSTRA PIPELINE</span><button class="btn sm" id="rReset">reset</button></div>
        <div class="reorder" id="rList"></div>
        <div class="note" id="rFeedback" style="margin-bottom:0"></div>`;
      break;
  }
  return `<section class="widget" aria-labelledby="${id}t">
    <div class="w-head"><span class="w-tag">LIVE LAB · ${String(n).padStart(2, '0')}</span><h3 id="${id}t">${L.wTitle}</h3><p>${L.wDesc}</p></div>
    <div class="w-body">${inner}</div>
  </section>`;
}

/* ---------------- BUILD ---------------- */

function buildLevels() {
  const host = $('#levels');
  LEVELS.forEach((L, i) => {
    const n = i + 1;
    const sec = document.createElement('section');
    sec.className = 'level';
    sec.id = L.id;
    sec.setAttribute('aria-labelledby', L.id + 't');
    sec.innerHTML = `<div class="wrap">
      <div class="level-head">
        <div class="lnum">${L.num}</div>
        <div><div class="kicker">${L.kicker}</div><h2 id="${L.id}t">${L.title}</h2></div>
      </div>
      <p class="stake"><b>STAKE</b><span>${L.stake}</span></p>
      ${L.concepts.map(concept).join('')}
      ${widgetShell(n, L)}
      <div class="note warn">${L.trap}</div>
      <div style="display:flex;justify-content:flex-end"><button class="btn sm donebtn" data-done="${L.id}">Mark level ${L.num} done</button></div>
    </div>`;
    host.appendChild(sec);
  });
}

/* ---------------- KRUSKAL ---------------- */

const KW = W.kruskal || {};
const K_EDGES = KW.edges || [];
const K_POS = KW.pos || {};
const K_N = Object.keys(K_POS).length;
const K_TARGET = Math.max(0, K_N - 1);
let kState = null;

function kInit() {
  kState = { i: 0, parent: { A: 'A', B: 'B', C: 'C', D: 'D', E: 'E', F: 'F' }, accepted: [], total: 0, log: [] };
  kRender();
}

function kFind(x) { while (kState.parent[x] !== x) { kState.parent[x] = kState.parent[kState.parent[x]]; x = kState.parent[x]; } return x; }

function kStep() {
  if (!kState || kState.i >= K_EDGES.length || kState.accepted.length >= K_TARGET) return false;
  const [u, v, w] = K_EDGES[kState.i++];
  const ru = kFind(u), rv = kFind(v);
  const ok = ru !== rv;
  if (ok) { kState.parent[ru] = rv; kState.accepted.push([u, v, w]); kState.total += w; }
  kState.log.push(`(${u}–${v}, ${w}) ${ok ? '<span class="ok">accepted</span>' : '<span class="bad">rejected · would close a cycle</span>'}`);
  return true;
}

function kRender() {
  const svg = $('#kSvg'); if (!svg) return;
  const accepted = kState ? kState.accepted.map(e => e[0] + e[1]) : [];
  const tried = kState ? K_EDGES.slice(0, kState.i) : [];
  const rejected = kState ? tried.filter(e => !accepted.includes(e[0] + e[1])).map(e => e[0] + e[1]) : [];
  const lines = K_EDGES.map(([u, v, w]) => {
    const k = u + v;
    const col = accepted.includes(k) ? 'var(--lime)' : rejected.includes(k) ? 'var(--coral)' : '#CFC7B7';
    const dash = rejected.includes(k) ? ' stroke-dasharray="6 5"' : '';
    const [x1, y1] = K_POS[u], [x2, y2] = K_POS[v];
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3"${dash}/><text x="${(x1 + x2) / 2}" y="${(y1 + y2) / 2 - 5}" font-family="ui-monospace,monospace" font-size="11" fill="#6B6357" text-anchor="middle">${w}</text>`;
  }).join('');
  const nodes = Object.entries(K_POS).map(([v, [x, y]]) =>
    `<circle cx="${x}" cy="${y}" r="16" fill="var(--card)" stroke="var(--ink)" stroke-width="2"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" fill="#1A1713">${v}</text>`).join('');
  svg.innerHTML = `<svg viewBox="0 0 540 230" class="diagram" role="img" aria-label="Weighted graph">${lines}${nodes}</svg>`;

  const list = $('#kList');
  list.innerHTML = K_EDGES.map(([u, v, w], i) => {
    const st = i < kState.i ? (accepted.includes(u + v) ? '<b style="background:var(--lime)">✓</b>' : '<b style="background:var(--coral)">✕</b>') : '·';
    return `<div style="font-family:var(--mono);font-size:12.5px;padding:.12rem 0">${st} ${u}–${v} <span class="muted">w=${w}</span></div>`;
  }).join('');
  const cnt = $('#kCount');
  if (cnt) cnt.textContent = `${kState.accepted.length} / ${K_TARGET} edges · total ${kState.total}`;
  const sum = $('#kSum');
  if (sum) sum.innerHTML = kState.accepted.length >= K_TARGET ? `<b>MST complete.</b> Total weight ${kState.total}.` : `Accepted so far: <b>${kState.total}</b>`;
  const log = $('#kLog');
  if (log) {
    log.style.display = kState.log.length ? 'block' : 'none';
    log.innerHTML = kState.log.map(l => `<div>${l}</div>`).join('');
  }
}

function kBind() {
  $('#kNext')?.addEventListener('click', () => { kStep(); kRender(); });
  $('#kRun')?.addEventListener('click', () => { while (kStep()) { } kRender(); });
  $('#kReset')?.addEventListener('click', kInit);
}

/* ---------------- EULER ---------------- */

function eRender() {
  const V = +$('#eV').value, E = +$('#eE').value;
  const F = E - V + 2;
  const bound = 3 * V - 6;
  $('#eVout').innerHTML = V + '<small>VERTICES</small>';
  $('#eEout').innerHTML = E + '<small>EDGES</small>';
  $('#eFout').innerHTML = (F > 0 ? F : '—') + '<small>FACES</small>';
  $('#eCount').textContent = `V=${V} · E=${E} · 3V−6=${bound}`;
  $('#eNote').innerHTML = `Euler: f = E − V + 2 = <b>${E - V + 2}</b>${F <= 0 ? ' (not a valid connected drawing: need E ≥ V − 1)' : ''}.`;
  $('#eVerdict').innerHTML = E <= bound
    ? `<b style="background:var(--lime)">E ≤ 3V − 6</b> — planarity is still possible.`
    : `<b style="background:var(--coral)">E &gt; 3V − 6</b> — cannot be planar.`;
  $('#eHint').innerHTML = `A maximal planar graph would have exactly <b>${bound}</b> edges and <b>${2 * V - 4}</b> triangular faces.`;
  const log = $('#eLog');
  if (log) log.innerHTML = `<div>V=${V}, E=${E} → f=${F}, bound=${bound} → ${E <= bound ? '<span class="ok">passes necessary test</span>' : '<span class="bad">violates necessary bound</span>'}</div>`;
}

function eBind() {
  $('#eV')?.addEventListener('input', eRender);
  $('#eE')?.addEventListener('input', eRender);
}

/* ---------------- COLOURING ---------------- */

const CW = W.colour || {};
const C_N = CW.n || 5;
const C_EDGES = CW.edges || [];
const C_PAL = CW.palette || [];
const C_FILL = ['#FFFDF7'].concat(C_PAL.map(function (p) { return p[1]; }));
const C_NAME = ['—'].concat(C_PAL.map(function (p) { return p[0]; }));
let cCols = new Array(C_N).fill(0);

function cRender() {
  const box = $('#cSvg'); if (!box) return;
  const cx = 170, cy = 145, r = 100;
  const pts = Array.from({ length: C_N }, (_, i) => [cx + r * Math.cos(-Math.PI / 2 + i * 2 * Math.PI / C_N), cy + r * Math.sin(-Math.PI / 2 + i * 2 * Math.PI / C_N)]);
  const conflicted = new Set();
  C_EDGES.forEach(([a, b]) => { if (cCols[a] && cCols[a] === cCols[b]) { conflicted.add(a); conflicted.add(b); } });
  const lines = C_EDGES.map(([a, b]) => {
    const bad = cCols[a] && cCols[a] === cCols[b];
    return `<line x1="${pts[a][0]}" y1="${pts[a][1]}" x2="${pts[b][0]}" y2="${pts[b][1]}" stroke="${bad ? 'var(--coral)' : 'var(--ink)'}" stroke-width="${bad ? 4 : 2}"/>`;
  }).join('');
  const nodes = pts.map(([x, y], i) => {
    const fill = cCols[i] ? C_FILL[cCols[i]] : '#FFFDF7';
    return `<circle class="cv" data-v="${i}" tabindex="0" role="button" aria-label="Vertex ${i}, click to recolour" cx="${x}" cy="${y}" r="20" fill="${fill}" stroke="${conflicted.has(i) ? 'var(--coral)' : 'var(--ink)'}" stroke-width="${conflicted.has(i) ? 4 : 2}" style="cursor:pointer"/>` + `<text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" style="pointer-events:none" fill="#1A1713">${i}</text>`;
  }).join('');
  box.innerHTML = `<svg viewBox="0 0 340 300" class="diagram" role="img" aria-label="Colourable graph">${lines}${nodes}</svg>`;
  box.querySelectorAll('.cv').forEach(c => {
    const i = +c.dataset.v;
    const set = () => {
      cCols[i] = (cCols[i] + 1) % (C_PAL.length + 1);
      cRender();
      document.querySelector(`#cSvg .cv[data-v="${i}"]`)?.focus();
    };
    c.addEventListener('click', set);
    c.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); set(); } });
  });
  const used = new Set(cCols.filter(x => x > 0));
  const uncoloured = cCols.filter(x => x === 0).length;
  $('#cCount').textContent = `${used.size} colours used · ${uncoloured} uncoloured`;
  const v = $('#cOut');
  if (conflicted.size) {
    v.innerHTML = `<b style="background:var(--coral)">${conflicted.size} vertices in conflict.</b> Adjacent vertices share a colour. Recolour one of each pair.`;
  } else if (uncoloured) {
    v.innerHTML = `No conflict so far. <b>${used.size}</b> colour${used.size === 1 ? '' : 's'} in use — finish colouring.`;
  } else {
    v.innerHTML = `<b style="background:var(--lime)">Proper colouring with ${used.size} colour${used.size === 1 ? '' : 's'}.</b> χ of this graph is 3, so 2 colours can never work.`;
  }
  $('#cHint').innerHTML = CW.hint || '';
  const log = $('#cLog');
  if (log) log.innerHTML = `<div>colours: ${cCols.map((x, i) => `${i}=${C_NAME[x]}`).join(' · ')}</div><div>${conflicted.size ? '<span class="bad">conflict edges present</span>' : '<span class="ok">no adjacent pair shares a colour</span>'}</div>`;
}

/* ---------------- POLYNOMIAL ---------------- */

let pFam = 'P';

function pRender() {
  const n = +$('#pN').value, k = +$('#pK').value;
  let formula = '', work = '', value = 0, chi = '';
  const prod = (m) => { let v = 1; for (let i = 0; i < m; i++) v *= (k - i); return v; };
  if (pFam === 'P') { value = k * Math.pow(k - 1, n - 1); formula = 'k(k−1)ⁿ⁻¹'; chi = '2'; work = `${k} · ${k - 1}^${n - 1} = ${value}`; }
  if (pFam === 'T') { value = k * Math.pow(k - 1, n - 1); formula = 'k(k−1)ⁿ⁻¹'; chi = '2'; work = `tree: ${k} · ${k - 1}^${n - 1} = ${value}`; }
  if (pFam === 'C') { value = Math.pow(k - 1, n) + (n % 2 ? -1 : 1) * (k - 1); formula = '(k−1)ⁿ + (−1)ⁿ(k−1)'; chi = n % 2 ? '3' : '2'; work = `${k - 1}^${n} ${n % 2 ? '−' : '+'} ${k - 1} = ${value}`; }
  if (pFam === 'K') { value = k < n ? 0 : prod(n); formula = 'k(k−1)…(k−n+1)'; chi = String(n); work = k < n ? `k < n, so no proper colouring: 0` : `${Array.from({ length: n }, (_, i) => k - i).join(' · ')} = ${value}`; }
  $('#pFormula').textContent = formula;
  $('#pWork').innerHTML = `P(${k}) with n = ${n}: <b>${work}</b>`;
  $('#pValue').innerHTML = `${value}<small>P(${k})</small>`;
  $('#pCount').textContent = `${pFam === 'P' ? 'path' : pFam === 'T' ? 'tree' : pFam === 'C' ? 'cycle' : 'complete'} · n=${n} · k=${k}`;
  $('#pVerdict').innerHTML = value === 0
    ? `<b style="background:var(--coral)">Zero.</b> k = ${k} is below χ = ${chi}, so no proper colouring exists.`
    : `<b style="background:var(--lime)">${value} colourings.</b> χ = ${chi} ≤ k = ${k}, so colourings exist.`;
  const log = $('#pLog');
  if (log) log.innerHTML = `<div>${formula} with n=${n}, k=${k} → <span class="${value ? 'ok' : 'bad'}">${value}</span></div><div>χ = ${chi}; P(k) ${value ? '&gt; 0' : '= 0'} at k=${k}</div>`;
}

function cBind() {
  $('#cReset')?.addEventListener('click', () => { cCols = new Array(C_N).fill(0); cRender(); });
}

function pBind() {
  $('#pFam')?.addEventListener('click', e => {
    const b = e.target.closest('button[data-v]'); if (!b) return;
    pFam = b.dataset.v;
    $('#pFam').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
    pRender();
  });
  $('#pN')?.addEventListener('input', pRender);
  $('#pK')?.addEventListener('input', pRender);
}

/* ---------------- DIJKSTRA ---------------- */

const DW = W.dijkstra || {};
const D_V = DW.vertices || [];
const D_E = DW.edges || [];
const D_POS = DW.pos || {};
let dSteps = [], dAt = 0;

function dBuild() {
  const dist = {}, P = {};
  D_V.forEach(function (v) { dist[v] = Infinity; P[v] = null; });
  if (D_V.length) dist[D_V[0]] = 0;
  const S = new Set();
  const steps = [];
  for (let r = 0; r < D_V.length; r++) {
    let v = null;
    D_V.forEach(x => { if (!S.has(x) && (v === null || dist[x] < dist[v])) v = x; });
    if (v === null) break;
    S.add(v);
    const log = [`settle <b>${v}</b> (dist ${dist[v]})`];
    D_E.filter(e => e[0] === v).forEach(([a, b, w]) => {
      const cand = dist[a] + w;
      if (cand < dist[b]) { dist[b] = cand; P[b] = a; log.push(`relax ${a}→${b}: ${cand - w}+${w}=<span class="ok">${cand}</span>`); }
      else log.push(`keep ${b} = ${dist[b] === Infinity ? '∞' : dist[b]} (via ${a} would be ${cand})`);
    });
    steps.push({ v, dist: { ...dist }, P: { ...P }, S: [...S], log });
  }
  dSteps = steps; dAt = 0;
}

function dRender() {
  const t = $('#dTable'); if (!t) return;
  if (!dSteps.length) dBuild();
  const s = dSteps[Math.max(0, dAt - 1)];
  const blankDist = {}, blankP = {};
  D_V.forEach(function (v) { blankDist[v] = Infinity; blankP[v] = null; });
  if (D_V.length) blankDist[D_V[0]] = 0;
  const dist = s ? s.dist : blankDist;
  const P = s ? s.P : blankP;
  t.innerHTML = `<table class="tbl"><thead><tr><th>step</th>${D_V.map(v => `<th>${v}</th>`).join('')}</tr></thead><tbody>
    <tr><td>dist</td>${D_V.map(v => `<td>${dist[v] === Infinity ? '∞' : dist[v]}</td>`).join('')}</tr>
    <tr><td>P</td>${D_V.map(v => `<td>${P[v] || '–'}</td>`).join('')}</tr>
  </tbody></table>`;
  const svg = $('#dSvg');
  if (svg) {
    const lines = D_E.map(([a, b, w]) => {
      const [x1, y1] = D_POS[a], [x2, y2] = D_POS[b];
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#9C9484" stroke-width="1.6" marker-end="url(#ar)"/><text x="${mx}" y="${my - 4}" font-family="ui-monospace,monospace" font-size="11" fill="#6B6357" text-anchor="middle">${w}</text>`;
    }).join('');
    const nodes = D_V.map(v => {
      const settled = s && s.S.includes(v);
      const [x, y] = D_POS[v];
      return `<circle cx="${x}" cy="${y}" r="18" fill="${settled ? 'var(--lime)' : 'var(--card)'}" stroke="var(--ink)" stroke-width="2"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" fill="#1A1713">${v}</text>`;
    }).join('');
    svg.innerHTML = `<svg viewBox="0 0 420 270" class="diagram"><defs><marker id="ar" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#9C9484"/></marker></defs>${lines}${nodes}</svg>`;
  }
  $('#dCount').textContent = s ? `settled ${s.S.length} / ${D_V.length} · last ${s.v}` : 'not started';
  const log = $('#dLog');
  if (log) {
    log.style.display = dAt ? 'block' : 'none';
    log.innerHTML = dSteps.slice(0, dAt).map((st, i) => `<div><span class="note" style="border:0;padding:0;background:none;color:var(--blue)">Step ${i + 1}</span> ${st.log.join(' · ')}</div>`).join('');
  }
}

function dBind() {
  $('#dNext')?.addEventListener('click', () => { if (dAt < dSteps.length) { dAt++; dRender(); } });
  $('#dRun')?.addEventListener('click', () => { dAt = dSteps.length; dRender(); });
  $('#dReset')?.addEventListener('click', () => { dAt = 0; dRender(); });
}

/* ---------------- FLOYD ---------------- */

const FW = W.floyd || {};
const F_V = FW.vertices || [];
const F_D0 = (FW.d0 || []).map(function (r) { return r.map(function (x) { return x === null ? Infinity : x; }); });
const F_P0 = FW.p0 || [];
let fSteps = [], fAt = 0;

function fBuild() {
  let D = F_D0.map(r => r.slice()), P = F_P0.map(r => r.slice());
  const steps = [{ k: 'init', D: D.map(r => r.slice()), P: P.map(r => r.slice()), changed: [] }];
  for (let k = 0; k < F_V.length; k++) {
    const changed = [];
    for (let i = 0; i < F_V.length; i++) for (let j = 0; j < F_V.length; j++) {
      if (i === k || j === k) continue;
      const alt = D[i][k] + D[k][j];
      if (alt < D[i][j]) { D[i][j] = alt; P[i][j] = P[k][j]; changed.push([i, j]); }
    }
    steps.push({ k: F_V[k], D: D.map(r => r.slice()), P: P.map(r => r.slice()), changed });
  }
  fSteps = steps; fAt = 0;
}

function fRender() {
  if (!fSteps.length) fBuild();
  const s = fSteps[fAt];
  const ch = new Set(s.changed.map(([i, j]) => i + ':' + j));
  const dt = m => `<table class="tbl"><thead><tr><th></th>${F_V.map(v => `<th>${v}</th>`).join('')}</tr></thead><tbody>${m.map((row, i) => `<tr><td><b>${F_V[i]}</b></td>${row.map((x, j) => `<td style="${ch.has(i + ':' + j) ? 'background:var(--lime)' : ''}">${x === Infinity ? '∞' : x}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  $('#fD').innerHTML = dt(s.D);
  $('#fP').innerHTML = dt(s.P);
  $('#fCount').textContent = `pivot ${s.k}`;
  const lastPivot = F_V[F_V.length - 1];
  const path = s.k === lastPivot
    ? 'Final: ' + (FW.checks || []).map(function (pair) {
        return '<b>' + pair[0] + '→' + pair[1] + '</b> = ' +
          s.D[F_V.indexOf(pair[0])][F_V.indexOf(pair[1])];
      }).join(' · ')
    : 'Reading D alone gives cost; read Π backwards from the destination for the route.';
  $('#fPath').innerHTML = path;
  $('#fLog').innerHTML = `<div><span style="color:var(--blue)">Pivot ${s.k}</span> ${s.changed.length ? s.changed.map(([i, j]) => `${F_V[i]}→${F_V[j]}`).join(', ') + ' updated' : 'no updates'}</div>`;
}

function fBind() {
  $('#fNext')?.addEventListener('click', () => { if (fAt < fSteps.length - 1) { fAt++; fRender(); } });
  $('#fRun')?.addEventListener('click', () => { fAt = fSteps.length - 1; fRender(); });
  $('#fReset')?.addEventListener('click', () => { fAt = 0; fRender(); });
}

/* ---------------- REORDER ---------------- */

const RW = W.reorder || {};
const R_ITEMS = RW.items || [];
const R_START = (RW.start || R_ITEMS.map(function (_, i) { return i; })).slice();
let rOrder = R_START.slice();

function rRender() {
  const box = $('#rList'); if (!box) return;
  box.innerHTML = rOrder.map((idx, pos) =>
    `<div class="reorder-item" data-idx="${idx}"><span class="mini">≡</span><span>${R_ITEMS[idx]}</span>
      <span class="mv-wrap"><button class="btn sm mv" data-dir="-1" aria-label="Move up">↑</button><button class="btn sm mv" data-dir="1" aria-label="Move down">↓</button></span></div>`).join('');
  box.querySelectorAll('.mv').forEach(b => b.addEventListener('click', () => {
    const pos = [...box.children].indexOf(b.closest('.reorder-item'));
    const dir = +b.dataset.dir;
    const tgt = pos + dir;
    if (tgt < 0 || tgt >= rOrder.length) return;
    [rOrder[pos], rOrder[tgt]] = [rOrder[tgt], rOrder[pos]];
    rRender();
  }));
  const ok = rOrder.every((v, i) => v === i);
  const fb = $('#rFeedback');
  if (fb) {
    fb.className = 'note ' + (ok ? 'good' : 'warn');
    fb.innerHTML = ok ? '<b>Correct.</b> Initialise → settle → relax → backtrack. Order matters.' : '<b>Not yet.</b> You cannot settle before initialising, and you cannot backtrack before relaxing.';
  }
}

function rBind() {
  $('#rReset')?.addEventListener('click', () => { rOrder = R_START.slice(); rRender(); });
}

/* ---------------- QUIZ ---------------- */

const QS_KEY = STORE + '_quiz_v2';
let quizState = {};

function buildQuiz() {
  const list = $('#quizList');
  list.innerHTML = QUIZ.map((q, i) => `<div class="q" data-q="${i}">
    <div class="q-head"><span class="q-n">${String(i + 1).padStart(2, '0')}</span><h3>${q.q}</h3><span class="lv">Level ${String(q.lv).padStart(2, '0')}</span></div>
    <div class="opts">${q.a.map((o, oi) => `<button class="opt" data-o="${oi}"><b>${'ABCD'[oi]}</b> <span>${o}</span></button>`).join('')}</div>
    <div class="why"><b>Why</b> ${q.why} <a href="#l${q.lv}">revisit level ${String(q.lv).padStart(2, '0')} →</a></div>
  </div>`).join('');
  list.addEventListener('click', e => {
    const b = e.target.closest('.opt'); if (!b) return;
    const box = b.closest('.q'); const qi = +box.dataset.q;
    if (box.dataset.answered) return;
    const oi = +b.dataset.o;
    box.dataset.answered = '1';
    box.querySelectorAll('.opt').forEach(x => { x.disabled = true; });
    const correct = oi === QUIZ[qi].c;
    b.classList.add(correct ? 'correct' : 'wrong');
    if (!correct) box.querySelector(`.opt[data-o="${QUIZ[qi].c}"]`).classList.add('correct');
    box.querySelector('.why').classList.add('show');
    quizState[qi] = oi;
    saveQuiz(); updateQuiz();
  });
  restoreQuiz();
  updateQuiz();
}

function restoreQuiz() {
  try { quizState = JSON.parse(localStorage.getItem(QS_KEY) || '{}'); } catch (e) { quizState = {}; }
  Object.entries(quizState).forEach(([qi, oi]) => {
    const box = document.querySelector(`.q[data-q="${qi}"]`); if (!box) return;
    box.dataset.answered = '1';
    box.querySelectorAll('.opt').forEach(x => { x.disabled = true; });
    const b = box.querySelector(`.opt[data-o="${oi}"]`);
    if (b) b.classList.add(oi === QUIZ[qi].c ? 'correct' : 'wrong');
    if (oi !== QUIZ[qi].c) box.querySelector(`.opt[data-o="${QUIZ[qi].c}"]`).classList.add('correct');
    box.querySelector('.why').classList.add('show');
  });
}

function saveQuiz() { try { localStorage.setItem(QS_KEY, JSON.stringify(quizState)); } catch (e) { } }

function updateQuiz() {
  const answered = Object.keys(quizState).length;
  const score = Object.entries(quizState).filter(([qi, oi]) => oi === QUIZ[qi].c).length;
  $('#quizScore').textContent = `${score} / ${QUIZ.length}`;
  $('#quizAnswered').textContent = `${answered} answered`;
  $('#quizBar').style.width = Math.round((answered / QUIZ.length) * 100) + '%';
  const sum = $('#quizSummary');
  if (answered === QUIZ.length) {
    sum.hidden = false;
    sum.innerHTML = `<b>${score} / ${QUIZ.length}.</b> ` + (score === QUIZ.length ? 'Perfect. Do the lab checklist, then teach it back.' : score >= QUIZ.length * 0.75 ? 'Solid. Re-read the ones you missed, then start the lab.' : 'Review the levels marked “revisit”, then retry.');
  } else { sum.hidden = true; }
}

function bindQuiz() {
  $('#quizReset')?.addEventListener('click', () => {
    quizState = {}; saveQuiz();
    document.querySelectorAll('.q').forEach(box => {
      delete box.dataset.answered;
      box.querySelectorAll('.opt').forEach(x => { x.disabled = false; x.classList.remove('correct', 'wrong'); });
      box.querySelector('.why').classList.remove('show');
    });
    updateQuiz();
  });
}

/* ---------------- PROGRESS ---------------- */

const DONE_KEY = STORE + '_done_v2';
const LAB_KEY = STORE + '_lab_v2';
let doneState = {}, labState = {};

function loadMeta() {
  try { doneState = JSON.parse(localStorage.getItem(DONE_KEY) || '{}'); } catch (e) { doneState = {}; }
  try { labState = JSON.parse(localStorage.getItem(LAB_KEY) || '{}'); } catch (e) { labState = {}; }
  document.querySelectorAll('.checklist input, .tasks input').forEach(cb => {
    if (labState[cb.id]) cb.checked = true;
    cb.addEventListener('change', () => {
      labState[cb.id] = cb.checked;
      try { localStorage.setItem(LAB_KEY, JSON.stringify(labState)); } catch (e) { }
      updateProgress();
    });
  });
  document.querySelectorAll('.donebtn').forEach(btn => {
    const k = btn.dataset.done;
    if (doneState[k]) { btn.classList.add('lime'); btn.textContent = 'Done ✓'; }
    btn.addEventListener('click', () => {
      doneState[k] = !doneState[k];
      btn.classList.toggle('lime', !!doneState[k]);
      btn.textContent = doneState[k] ? 'Done ✓' : btn.dataset.done === 'quiz' ? 'Mark quiz done' : 'Mark level ' + btn.closest('.level').querySelector('.lnum').textContent + ' done';
      try { localStorage.setItem(DONE_KEY, JSON.stringify(doneState)); } catch (e) { }
      updateProgress();
    });
  });
}

function updateProgress() {
  const total = LEVELS.length + 1;
  const done = LEVELS.filter(l => doneState[l.id]).length + (doneState.quiz ? 1 : 0);
  $('#doneBadge').textContent = `${done} / ${total} DONE`;
}

/* ---------------- CHROME ---------------- */

function initChrome() {
  const bar = $('#readbar');
  const onScroll = () => {
    const h = document.documentElement;
    const pct = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
    if (bar) bar.style.width = (pct * 100) + '%';
    let cur = '';
    document.querySelectorAll('section[id]').forEach(s => { if (s.getBoundingClientRect().top <= 90) cur = s.id; });
    document.querySelectorAll('.navpills .pill').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + cur));
  };
  document.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/* ---------------- INIT ---------------- */

document.addEventListener('DOMContentLoaded', () => {
  buildLevels();
  kInit(); kBind();
  eRender(); eBind();
  cRender(); cBind();
  pRender(); pBind();
  dBuild(); dRender(); dBind();
  fBuild(); fRender(); fBind();
  rRender(); rBind();
  buildQuiz(); bindQuiz();
  loadMeta();
  updateProgress();
  initChrome();
});
})();
