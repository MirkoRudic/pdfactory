// PDFactory - UI. Plain JS, no build step.
// Coordinates of objects are display points of the page (rotation applied, origin top-left, 1 = 1 pt).
"use strict";
window.VD_LABELS = { cancel: "Cancel", ok: "Continue", message: "OK", save: "Save" };   // UI is English (T1)
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const PT = 96 / 72;                       // px per pt at 100%
const SRC_COLORS = ["#e0302b", "#4f8fd9", "#4caf50", "#c062d9", "#e5734d", "#3fb8b0"];
const COLORS = ["#000000", "#ffffff", "#1f3a8a", "#c62f34", "#2e7d32", "#d9a441"];
const MARKS = ["#ffd600", "#7ee07e", "#7fd3ff", "#ff9bd2"];

const S = {
  docs: [], cur: null, mode: "read", zoom: 1, fit: "auto", tool: "select", shapeKind: "rect",
  sel: null, fonts: [], defFont: "Arial", pid: null, hits: [], hit: -1, cropMode: false,
  def: {
    text: { font: null, size: 12, color: "#000000", bold: false, italic: false, underline: false, strike: false, align: "left", lineHeight: 1.2 },
    shape: { stroke: "#c62f34", fill: "", width: 2, opacity: 1 },
    mark: { color: "#ffd600", opacity: 0.4 },
  },
};
const textCache = new Map();   // "src:page" -> {words, spans}
const formCache = new Map();
let uidN = 0;
const newUid = () => "u" + Date.now().toString(36) + (uidN++).toString(36);
const D = () => S.docs.find((d) => d.key === S.cur) || null;

// ---------- formatting (T2) ----------
function formatNumber(n, dec = 0) {
  const s = Math.abs(n).toFixed(dec).split(".");
  s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return (n < 0 ? "-" : "") + s.join(".");
}
function formatPercent(p) { return Math.round(p * 100) + "%"; }
function formatMm(pt) { return formatNumber(pt / 72 * 25.4, 0) + " mm"; }
function formatDate(iso) {
  const d = new Date(iso); const p = (n) => String(n).padStart(2, "0");
  return `${p(d.getDate())}.${p(d.getMonth() + 1)}.${d.getFullYear()}`;
}

function formatTime(d) {
  const p = (n) => String(n).padStart(2, "0");
  return `${p(d.getHours())}:${p(d.getMinutes())}`;
}

// ---------- api ----------
async function api(path, opt = {}) {
  const o = { method: opt.body !== undefined || opt.form ? "POST" : (opt.method || "GET"), headers: {} };
  if (opt.form) o.body = opt.form;
  else if (opt.body !== undefined) { o.body = JSON.stringify(opt.body); o.headers["Content-Type"] = "application/json"; }
  let r;
  try { r = await fetch(path, o); } catch (e) { throw new Error("PDFactory is not responding. Start it again."); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || "Something went wrong.");
  return j;
}
async function safe(fn) {
  try { return await fn(); } catch (e) { await vd.message(e.message); return null; }
}
// UI33: corner messages stack (newest at the bottom, at most 3), hover spreads them; UI35: undo instead of a confirm
function toastBox() {
  let b = $(".toasts"); if (!b) { b = document.createElement("div"); b.className = "toasts"; document.body.appendChild(b); }
  return b;
}
function showToast(t, ms) {
  const b = toastBox(); t.classList.add("toast", "enter"); b.appendChild(t);
  while (b.children.length > 3) b.firstElementChild.remove();
  const gone = () => { t.classList.add("out"); setTimeout(() => t.remove(), 220); };
  let tm = setTimeout(gone, ms);
  t.onmouseenter = () => clearTimeout(tm); t.onmouseleave = () => { tm = setTimeout(gone, 1500); };
  return t;
}
const OK_ICON = `<svg class="ok" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="#4caf50" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="9" r="7"/><path d="M5.6 9.2l2.3 2.3 4.6-4.7"/></svg>`;
function toast(text, ms = 3000) {
  const t = document.createElement("div"); t.textContent = text;
  return showToast(t, ms);
}
function undoToast(text) {       // the action already happened; Undo (or Ctrl+Z) takes it back
  const t = document.createElement("div");
  t.innerHTML = `${OK_ICON}<span></span><button class="ghost">Undo</button>`;
  $("span", t).textContent = text;
  $("button", t).onclick = () => { undo(); t.remove(); };
  return showToast(t, 6000);
}
function icon(id, cls = "icon") { return `<svg class="${cls}"><use href="#i-${id}"/></svg>`; }
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

// ---------- documents (workspaces) ----------
function itemsFromInfo(info) {
  return info.pages.map((p, i) => ({ uid: newUid(), src: info.id, page: i, rot: 0, w: p.w, h: p.h }));
}
function addDoc(info) {
  const d = {
    key: newUid(), name: info.name, path: info.path, items: itemsFromInfo(info), objects: {}, forms: {},
    dirty: false, hist: [], fut: [], osel: new Set(), srcInfo: { [info.id]: info }, scroll: 0,
  };
  S.docs.push(d);
  S.fit = "auto";              // a newly opened file fits its first page
  switchDoc(d.key);
  autoOcr();
  return d;
}
function itemDims(it) { return it.rot % 180 ? [it.h, it.w] : [it.w, it.h]; }
function snapshot(d) { return JSON.stringify({ items: d.items, objects: d.objects, forms: d.forms }); }
function commit(d = D()) {
  if (!d) return;
  const so = selObj(); if (so && so._fresh && so.type === "fix") so._fresh = false;   // its look changed in the panel
  d.hist.push(snapshot(d)); if (d.hist.length > 100) d.hist.shift();
  // callers change the document right after commit(): save it once they are done (it was saved before)
  d.fut = []; d.dirty = true; setTimeout(persist); renderChrome();
}
function undo(redo = false) {
  const d = D(); if (!d) return;
  const from = redo ? d.fut : d.hist, to = redo ? d.hist : d.fut;
  if (!from.length) return;
  to.push(snapshot(d));
  const s = JSON.parse(from.pop());
  d.items = s.items; d.objects = s.objects; d.forms = s.forms;
  // back at the first step = as it was opened or last saved; a doc restored with unsaved edits stays unsaved
  d.dirty = d.hist.length > 0 || !!d.base;
  S.sel = null; renderAll(); persist();
}
async function openPaths(paths) {
  const r = await safe(() => api("/api/open", { body: { paths } }));
  if (r) r.docs.forEach(addDoc);
}
async function pickOpen() {
  const r = await safe(() => api("/api/pick-open", { body: {} }));
  if (r) r.docs.forEach(addDoc);
}
async function uploadFiles(files) {
  for (const f of files) {
    const fd = new FormData(); fd.append("file", f);
    const info = await safe(() => api("/api/upload", { form: fd }));
    if (info) addDoc(info);
  }
}
async function closeDoc(key) {
  const d = S.docs.find((x) => x.key === key); if (!d) return;
  if (d.dirty && !(await vd.confirm(`“${d.name}” has unsaved changes. Close without saving?`, { ok: "Close", danger: true }))) return;
  const used = new Set(S.docs.filter((x) => x !== d).flatMap((x) => x.items.map((i) => i.src)));
  for (const s of new Set(d.items.map((i) => i.src))) if (!used.has(s)) api("/api/close/" + s, { body: {} }).catch(() => {});
  S.docs = S.docs.filter((x) => x !== d);
  S.cur = S.docs.length ? S.docs[S.docs.length - 1].key : null;
  S.sel = null; renderAll(); persist();
}
// Deleting pages drops their edits, but an image placed "on all pages" moves to the first page left:
// it belongs to the whole document, not to the page it was inserted on (QA 27.11.2026).
function dropPages(d, uids) {
  const gone = new Set(uids);
  d.items = d.items.filter((x) => !gone.has(x.uid));
  const keep = [];
  for (const u of gone) {
    for (const o of d.objects[u] || []) if (o.type === "image" && o.allPages) keep.push(o);
    delete d.objects[u];
  }
  if (keep.length && d.items.length) (d.objects[d.items[0].uid] ||= []).push(...keep);
}
function switchDoc(key) {
  const old = D(); if (old) old.scroll = $("#pages").scrollTop;
  S.cur = key; S.sel = null; S.hits = []; S.hit = -1; $("#q").value = ""; $("#qn").textContent = "";
  renderAll(); persist();
  const d = D(); if (d) requestAnimationFrame(() => {
    $("#pages").scrollTop = d.scroll || 0;
    const pg = $(`.page[data-i="${d.curPage || 0}"]`); if (pg) centerX(pg);
  });
}

// ---------- persistence (window closed by accident: the server keeps the files) ----------
function persist() {
  try {
    localStorage.setItem("pdfactory.ws", JSON.stringify({
      pid: S.pid, cur: S.cur,
      docs: S.docs.map((d) => ({ key: d.key, name: d.name, path: d.path, items: d.items, objects: realObjects(d.objects), forms: d.forms, dirty: d.dirty, srcInfo: d.srcInfo })),
    }));
  } catch (e) { /* storage unavailable: nothing to restore later */ }
}
async function restore() {
  try {                                          // workspace saved under the first name
    for (const k of ["ws", "upd"]) {
      const o = localStorage.getItem("pdfabrika." + k);
      if (o !== null) { if (localStorage.getItem("pdfactory." + k) === null) localStorage.setItem("pdfactory." + k, o); localStorage.removeItem("pdfabrika." + k); }
    }
  } catch (e) { /* no storage */ }
  const st = await api("/api/start").catch(() => ({}));
  if (st.clear) { try { localStorage.removeItem("pdfactory.ws"); } catch (e) { /* no storage */ } return; }   // quit with X: files ended
  let ws; try { ws = JSON.parse(localStorage.getItem("pdfactory.ws") || "null"); } catch (e) { ws = null; }
  if (!ws || !ws.docs || !ws.docs.length) return;
  if (ws.pid === S.pid) {
    for (const d of ws.docs) S.docs.push({ ...d, base: !!(d.dirty || d.base), hist: [], fut: [], osel: new Set(), scroll: 0 });
    S.cur = ws.cur;
    return;
  }
  // server restarted: it keeps session copies of open files, so the same ids still work (merged files,
  // dropped files and inserted images included); only a doc it no longer knows is reopened from disk
  // A doc without unsaved edits that has its file on disk is read from the disk again (it may have changed).
  for (const d of ws.docs) {
    const srcs = [...new Set(d.items.map((i) => i.src))];
    const fromCopy = d.dirty || d.base || !d.path;
    const known = fromCopy ? await Promise.all(srcs.map((id) => api("/api/src/" + id).then(() => true, () => false))) : [];
    if (fromCopy && srcs.length && known.every(Boolean)) {
      S.docs.push({ ...d, base: !!(d.dirty || d.base), hist: [], fut: [], osel: new Set(), scroll: 0 });
      continue;
    }
    srcs.forEach((id, k) => { if (known[k]) api("/api/close/" + id, { body: {} }).catch(() => {}); });   // not used now
    if (!d.path) continue;
    try {
      const r = await api("/api/open", { body: { paths: [d.path] } });
      const info = r.docs[0];
      const srcs = new Set(d.items.map((i) => i.src));
      if (srcs.size === 1 && d.dirty) {
        const nd = { ...d, base: true, hist: [], fut: [], osel: new Set(), scroll: 0, srcInfo: { [info.id]: info } };
        nd.items = d.items.filter((i) => i.page < info.pages.length).map((i) => ({ ...i, src: info.id }));
        S.docs.push(nd);
      } else {
        S.docs.push({ key: newUid(), name: info.name, path: info.path, items: itemsFromInfo(info), objects: {}, forms: {},
          dirty: false, hist: [], fut: [], osel: new Set(), srcInfo: { [info.id]: info }, scroll: 0 });
      }
    } catch (e) { /* file moved or deleted */ }
  }
  S.cur = S.docs.some((d) => d.key === ws.cur) ? ws.cur : S.docs.length ? S.docs[0].key : null;
}

// ---------- chrome: header, tabs, footer ----------
function renderChrome() {
  const d = D();
  document.title = d ? `PDFactory - ${d.dirty ? "● " : ""}${d.name}` : "PDFactory";   // name shown in the window title bar
  $$(".mode").forEach((b) => { b.classList.toggle("on", !!d && b.dataset.mode === S.mode); b.disabled = !d; });
  ["#bSaveMenu", "#bPrint"].forEach((s) => ($(s).disabled = !d));
  $("#bSave").disabled = !d || (!d.dirty && !!d.path);      // active only with changes (or a new file not saved yet)
  $("#bUndo").disabled = !d || !d.hist.length; $("#bRedo").disabled = !d || !d.fut.length;   // undo for every mode
  const tabs = $("#tabs");
  tabs.hidden = !S.docs.length;          // the tab with the file name stays even with one open file (Mirko, 4.12.2026)
  tabs.innerHTML = "";
  for (const x of S.docs) {
    const b = document.createElement("button");
    b.className = "tab" + (x.key === S.cur ? " on" : "");
    b.innerHTML = (x.dirty ? '<i class="dot"></i>' : "") + `<span>${esc(x.name)}</span><button class="x" aria-label="Close" data-tip="Close (Ctrl+W)">${icon("x")}</button>`;
    b.onclick = (e) => { if (e.target.closest(".x")) closeDoc(x.key); else if (x.key !== S.cur) switchDoc(x.key); };
    tabs.appendChild(b);
  }
  renderFooter();
}
function renderFooter() {
  const d = D();
  if (!d) { $("#fLeft").textContent = ""; $("#fMid").textContent = ""; return; }
  if (S.mode === "pages") $("#fLeft").textContent = `${formatNumber(d.items.length)} pages · ${formatNumber(d.osel.size)} selected`;
  else $("#fLeft").textContent = `Page ${formatNumber((d.curPage || 0) + 1)} of ${formatNumber(d.items.length)}`;
  $("#zTxt").textContent = formatPercent(S.zoom);
  $("#zSlide").value = zoomToSlider(S.zoom);
  $("#zSlide").style.setProperty("--zp", zoomToSlider(S.zoom) / 10 + "%");   // filled part of the track
  $$(".bottom .fzoom button, .bottom .fzoom input").forEach((b) => (b.disabled = S.mode === "pages"));
}
function setMode(m) {
  if (!D()) return;
  S.mode = m; S.sel = null; S.cropMode = false;
  if (m === "edit" && S.hits.length) { S.hits = []; S.hit = -1; $("#q").value = ""; $("#qn").textContent = ""; }
  S.tool = m === "edit" ? "fix" : "select";     // Edit opens on "Edit text": a click on a line edits it at once
  renderAll();
  const d = D();
  if (m !== "pages") requestAnimationFrame(() => scrollToPage(d.curPage || 0));   // UI2: same page in every mode
}
function renderAll() {
  const d = D();
  document.body.className = `mode-${S.mode} tool-${S.tool}`;
  $("#start").hidden = !!d;
  $("#viewer").hidden = !d || S.mode === "pages";
  $("#organizer").hidden = !d || S.mode !== "pages";
  renderVbar();
  renderChrome();
  if (!d) { renderStart(); return; }
  if (S.mode === "pages") renderOrganizer();
  else renderViewer();
}

// ---------- start screen ----------
async function renderStart() {
  const r = await api("/api/recent").catch(() => ({ recent: [] }));
  const box = $("#recent");
  box.innerHTML = r.recent.length ? "<h3>Recent</h3>" : "";
  for (const x of r.recent.slice(0, 8)) {
    const b = document.createElement("button");
    b.innerHTML = `<span>${esc(x.name)}</span><span class="rp">${esc(x.path)}</span>`;
    b.onclick = () => openPaths([x.path]);
    box.appendChild(b);
  }
}

// ---------- viewer (read + edit) ----------
let io = null, farIo = null, fillNo = 0;
let filled = new Set(), near = new Set();   // pages with content; pages at most 3000 px from the window
function scale() { return S.zoom * PT; }
function fitZoom() {
  const d = D(); if (!d) return 1;
  const avail = $("#pages").clientWidth - 48 - 12;
  const it = d.items[d.curPage || 0] || d.items[0];
  const w = itemDims(it)[0];                        // the page being read (first page on open); not the widest page
  const width = avail / (w * PT);
  if (S.fit === "page") {                           // the whole page in the window
    const h = itemDims(it)[1];
    const availH = $("#pages").clientHeight - 48;
    return Math.max(0.25, Math.min(4, width, availH / (h * PT)));
  }
  // "auto" (on open): page width, but never above 100% - an A4 page at 161% on a wide screen is too big
  return Math.max(0.25, Math.min(S.fit === "width" ? 2 : 1, width));
}
function renderViewer() {
  const d = D();
  renderThumbs(); renderPanel(); renderVbar();
  if (S.fit) S.zoom = fitZoom();
  const host = $("#pages");
  host.innerHTML = "";
  const inner = document.createElement("div");
  inner.className = "pages-in";
  host.appendChild(inner);
  if (io) io.disconnect();
  io = new IntersectionObserver((ents) => ents.forEach((e) => { if (e.isIntersecting) fillPage(e.target); }), { root: host, rootMargin: "600px 0px" });
  if (farIo) farIo.disconnect();
  filled = new Set(); near = new Set();
  farIo = new IntersectionObserver((ents) => {
    for (const e of ents) e.isIntersecting ? near.add(e.target) : near.delete(e.target);
    for (const pg of filled) if (!near.has(pg)) emptyPage(pg);
  }, { root: host, rootMargin: "3000px 0px" });
  d.items.forEach((it, i) => {
    const [w, h] = itemDims(it);
    const pg = document.createElement("div");
    pg.className = "page"; pg.dataset.i = i; pg.dataset.uid = it.uid;
    pg.style.width = w * scale() + "px"; pg.style.height = h * scale() + "px";
    inner.appendChild(pg);
    io.observe(pg); farIo.observe(pg);
  });
  renderFooter();
}
function pageImgUrl(it, px) { return `/api/src/${it.src}/page/${it.page}.png?w=${Math.round(px)}&rot=${it.rot}`; }
function fillPage(pg) {
  const d = D(); const it = d.items[+pg.dataset.i]; if (!it) return;
  const [w] = itemDims(it);
  const px = Math.min(3600, w * scale() * (window.devicePixelRatio || 1));
  const want = pageImgUrl(it, Math.ceil(px / 100) * 100);
  let img = $("img.pg", pg);
  if (!img) { img = document.createElement("img"); img.className = "pg"; img.alt = ""; pg.appendChild(img); }
  if (img.dataset.src !== want) { img.dataset.src = want; img.src = want; }
  filled.add(pg);
  if (!pg.dataset.filled) {
    pg.dataset.filled = String(++fillNo);
    buildOverlay(pg);
    if (S.mode === "read") buildTextLayer(pg, it);
    drawHits(pg);
  }
}
// A page read long ago gives its picture and text back: 300 dense pages took 1.9 GB (28.12.2026). fillPage builds it
// again on return. A page being worked on (typing, selected object, selected text) stays.
function emptyPage(pg) {
  const sel = getSelection();
  if (pg.contains(document.activeElement) || $(".obj.sel", pg) || (!sel.isCollapsed && sel.containsNode(pg, true))) return;
  const d = D(); const it = d && d.items[+pg.dataset.i];
  pg.innerHTML = "";
  delete pg.dataset.filled;
  filled.delete(pg);
  if (it) textCache.delete(it.src + ":" + it.page);
}
function relayout() {   // zoom changed: resize pages, keep the reading position (UI2)
  const d = D(); const host = $("#pages");
  const ratio = host.scrollTop / Math.max(1, host.scrollHeight);
  $$(".page", host).forEach((pg) => {
    const it = d.items[+pg.dataset.i]; const [w, h] = itemDims(it);
    pg.style.width = w * scale() + "px"; pg.style.height = h * scale() + "px";
    $$(".tl,.ol,.hit,.fld", pg).forEach((x) => x.remove());
    delete pg.dataset.filled;
  });
  host.scrollTop = ratio * host.scrollHeight;
  const cur = $(`.page[data-i="${d.curPage || 0}"]`, host); if (cur) centerX(cur);
  clearTimeout(relayout.t);
  relayout.t = setTimeout(() => $$(".page", host).forEach((pg) => { const r = pg.getBoundingClientRect(); const hr = host.getBoundingClientRect();
    if (r.bottom > hr.top - 600 && r.top < hr.bottom + 600) fillPage(pg); }), 120);
  renderFooter();
}
function setZoom(z, fit = false) {   // fit: false | "auto" | "width" | "page"
  S.fit = fit; S.zoom = Math.max(0.25, Math.min(4, z));
  if (fit) S.zoom = fitZoom();
  relayout();
}
function rotRect(r, W, H, rot) {   // r=[x0,y0,x1,y1] on a page W x H, rotated clockwise by rot
  const pts = [[r[0], r[1]], [r[2], r[3]]].map(([x, y]) =>
    rot === 90 ? [H - y, x] : rot === 180 ? [W - x, H - y] : rot === 270 ? [y, W - x] : [x, y]);
  return [Math.min(pts[0][0], pts[1][0]), Math.min(pts[0][1], pts[1][1]), Math.max(pts[0][0], pts[1][0]), Math.max(pts[0][1], pts[1][1])];
}
async function getText(it) {
  const k = it.src + ":" + it.page;
  if (!textCache.has(k)) textCache.set(k, api(`/api/src/${it.src}/page/${it.page}/text`).catch(() => ({ words: [], spans: [] })));
  return textCache.get(k);
}
const measureCtx = document.createElement("canvas").getContext("2d");
async function buildTextLayer(pg, it) {
  if (it.rot) return;   // pages rotated in "Strane" get their text layer after saving
  const fill = pg.dataset.filled;
  const t = await getText(it);
  if (!pg.isConnected || pg.dataset.filled !== fill) return;      // emptied or built again meanwhile
  const sc = scale();
  const tl = document.createElement("div"); tl.className = "tl";
  const frag = document.createDocumentFragment();
  for (const [x0, y0, x1, y1, txt] of t.words) {
    const s = document.createElement("span");
    const h = (y1 - y0) * sc, w = (x1 - x0) * sc;
    const fs = h * 0.88;
    s.textContent = txt + " ";
    measureCtx.font = `${fs}px sans-serif`;
    const nat = measureCtx.measureText(txt).width || 1;
    s.style.cssText = `left:${x0 * sc}px;top:${y0 * sc + h * 0.06}px;font-size:${fs}px;transform:scaleX(${w / nat})`;
    frag.appendChild(s);
  }
  tl.appendChild(frag); pg.appendChild(tl);
  // links: web/mail addresses ask first (the address is shown, a PDF can hide a different one behind its text);
  // links inside the document jump to that page at once
  if (t.links && t.links.length) {
    const ll = document.createElement("div"); ll.className = "lnks";
    for (const l of t.links) {
      const a = document.createElement("a");
      const [x0, y0, x1, y1] = l.bbox;
      a.style.cssText = `left:${x0 * sc}px;top:${y0 * sc}px;width:${(x1 - x0) * sc}px;height:${(y1 - y0) * sc}px`;
      a.title = l.uri ? l.uri : `Page ${l.page + 1}`;
      a.onclick = (e) => { e.preventDefault(); followLink(l, it); };
      ll.appendChild(a);
    }
    pg.appendChild(ll);
  }
}
async function followLink(l, it) {
  if (l.uri) {
    const ok = await vd.confirm(`Open this address?\n\n${l.uri}`, { ok: "Open" });
    if (!ok) return;
    const r = await api("/api/open-url", { body: { url: l.uri } }).catch((e) => ({ ok: false, error: String(e) }));
    if (r && r.ok === false) await vd.message(r.error || "The link could not be opened.");
    return;
  }
  const d = D(); if (!d) return;
  const i = d.items.findIndex((x) => x.src === it.src && x.page === l.page);   // the page may have moved in "Pages"
  if (i >= 0) scrollToPage(i);
}

// Copying text: the browser joins the word boxes with spaces only and keeps a trailing space; a double click
// stops at "-" (an account number "123-4567890123456-78" became "4567890123456"). So: a double click selects the
// whole PDF word, and a copy is rebuilt from the selected words with line breaks and no stray spaces.
document.addEventListener("dblclick", (e) => {
  const sp = e.target.closest && e.target.closest(".tl span");
  if (!sp || !sp.firstChild) return;
  const r = document.createRange();
  r.setStart(sp.firstChild, 0); r.setEnd(sp.firstChild, sp.textContent.trimEnd().length);
  const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
});
document.addEventListener("copy", (e) => {
  const sel = getSelection();
  if (!sel.rangeCount || sel.isCollapsed) return;
  const rg = sel.getRangeAt(0);
  const host = (n) => (n.nodeType === 1 ? n : n.parentElement);
  if (!host(rg.commonAncestorContainer).closest(".tl, .page, #pages")) return;
  const spans = $$(".tl span").filter((x) => sel.containsNode(x, true));
  if (!spans.length) return;
  let out = "", prev = null;
  for (const x of spans) {
    let t = x.textContent;
    if (x.firstChild === rg.endContainer || x === rg.endContainer) t = t.slice(0, rg.endOffset);
    if (x.firstChild === rg.startContainer || x === rg.startContainer) t = t.slice(rg.startOffset);
    t = t.trim();
    if (!t) continue;
    if (prev) {
      const samePage = prev.parentElement === x.parentElement;
      const sameLine = samePage && Math.abs(parseFloat(prev.style.top) - parseFloat(x.style.top)) < parseFloat(x.style.fontSize) * 0.5;
      out += sameLine ? " " : "\n";
    }
    out += t; prev = x;
  }
  if (!out) return;
  e.clipboardData.setData("text/plain", out);
  e.preventDefault();
});

// thumbnails
let tio = null;
function renderThumbs() {
  const d = D(); const box = $("#thumbs");
  box.innerHTML = "";
  if (tio) tio.disconnect();
  tio = new IntersectionObserver((ents) => ents.forEach((e) => {
    const im = $("img", e.target);
    if (!e.isIntersecting) im.removeAttribute("src");        // far away: its memory goes back (see emptyPage)
    else if (!im.src) im.src = im.dataset.src;
  }), { root: box, rootMargin: "1200px 0px" });
  d.items.forEach((it, i) => {
    const [w, h] = itemDims(it);
    const k = 112 / Math.max(w, h * 0.75);
    const b = document.createElement("button");
    b.className = "thumb" + (i === (d.curPage || 0) ? " on" : "");
    b.innerHTML = `<img class="ti" width="${Math.round(w * k)}" height="${Math.round(h * k)}" alt=""><span>${i + 1}</span>`;
    $("img", b).dataset.src = pageImgUrl(it, 240);
    b.onclick = () => scrollToPage(i);
    b.oncontextmenu = (e) => { e.preventDefault(); thumbMenu(e, i); };
    // drag to change the order of pages (same as in Pages)
    b.draggable = true;
    b.ondragstart = (e) => { S.tdrag = i; e.dataTransfer.effectAllowed = "move"; };
    b.ondragover = (e) => {
      if (S.tdrag == null) return; e.preventDefault();
      const r = b.getBoundingClientRect(); const up = e.clientY < r.top + r.height / 2;
      $$(".thumb", box).forEach((x) => x.classList.remove("drop-t", "drop-b"));
      b.classList.add(up ? "drop-t" : "drop-b");
    };
    b.ondrop = (e) => {
      e.preventDefault(); const from = S.tdrag; S.tdrag = null; if (from == null) return;
      const r = b.getBoundingClientRect(); let to = e.clientY < r.top + r.height / 2 ? i : i + 1;
      if (to > from) to--;
      if (to === from) { renderThumbs(); return; }
      commit();
      const [it] = d.items.splice(from, 1); d.items.splice(to, 0, it);
      d.curPage = to; renderAll();
    };
    b.ondragend = () => { S.tdrag = null; $$(".thumb", box).forEach((x) => x.classList.remove("drop-t", "drop-b")); };
    box.appendChild(b); tio.observe(b);
  });
}
// right click on a page in the left column: our own menu (the browser's menu has nothing useful here)
function thumbMenu(e, i) {
  closeMenus();
  const d = D(); const it = d.items[i];
  const m = document.createElement("div"); m.className = "ctxm";
  const add = (ic, label, fn, danger, off) => {
    const x = document.createElement("button"); x.type = "button"; if (danger) x.className = "danger"; x.disabled = !!off;
    x.innerHTML = icon(ic) + esc(label); x.onclick = () => { closeMenus(); fn(); }; m.appendChild(x);
  };
  add("copy", "Copy page as image", () => copyPageImage(it));
  add("rot-r", "Rotate right", () => { commit(); const [W, H] = itemDims(it); for (const o of d.objects[it.uid] || []) rotObj(o, W, H, 90); it.rot = (it.rot + 90) % 360; renderAll(); });
  add("arrow-up", "Move up", () => { if (!i) return; commit(); d.items.splice(i - 1, 0, d.items.splice(i, 1)[0]); d.curPage = i - 1; renderAll(); }, false, i === 0);
  add("arrow-down", "Move down", () => { if (i >= d.items.length - 1) return; commit(); d.items.splice(i + 1, 0, d.items.splice(i, 1)[0]); d.curPage = i + 1; renderAll(); }, false, i >= d.items.length - 1);
  add("trash", "Delete page", async () => {
    if (d.items.length === 1) { await vd.message("Can't delete the only page."); return; }
    commit(); dropPages(d, [it.uid]); d.curPage = Math.min(i, d.items.length - 1); renderAll();
  }, true);
  document.body.appendChild(m);
  const w = m.offsetWidth, h = m.offsetHeight;
  m.style.left = Math.min(e.clientX, innerWidth - w - 8) + "px";
  m.style.top = Math.min(e.clientY, innerHeight - h - 8) + "px";
  setTimeout(() => document.addEventListener("pointerdown", (ev) => { if (!m.contains(ev.target)) closeMenus(); }, { once: true }));
}
function closeMenus() { $$(".ctxm").forEach((x) => x.remove()); }
async function copyPageImage(it) {
  try {
    const [w] = itemDims(it);
    const blob = await (await fetch(pageImgUrl(it, Math.min(3600, Math.round(w * 300 / 72))))).blob();   // 300 dpi
    await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
    toast("Page copied as image.");
  } catch (err) { toast("Copying failed."); }
}
// no browser menu anywhere in the app, except where text is typed or selected (copy / paste)
document.addEventListener("contextmenu", (e) => {
  const t = e.target;
  if (t.closest("input, textarea, [contenteditable=true]")) return;
  if (String(getSelection() || "").trim()) return;
  e.preventDefault();
});
function scrollToPage(i, offsetPt = 0) {
  const pg = $(`.page[data-i="${i}"]`); if (!pg) return;
  const host = $("#pages");
  host.scrollTop = pg.offsetTop - 24 + offsetPt * scale();
  centerX(pg);
}
function centerX(pg) {     // wider pages make the strip wider than the window: keep the page being read in the middle
  const host = $("#pages");
  const p = pg.getBoundingClientRect(), h = host.getBoundingClientRect();   // offsetLeft counted from the window, not the strip
  host.scrollLeft = Math.max(0, host.scrollLeft + (p.left + p.width / 2) - (h.left + host.clientWidth / 2));
}
function trackPage() {
  const d = D(); if (!d || S.mode === "pages") return;
  const host = $("#pages"); const mid = host.scrollTop + host.clientHeight * 0.35;
  let cur = 0;
  for (const pg of $$(".page", host)) { if (pg.offsetTop <= mid) cur = +pg.dataset.i; else break; }
  if (cur !== d.curPage) {
    d.curPage = cur; renderFooter();
    $$(".thumb").forEach((t, i) => t.classList.toggle("on", i === cur));
    const t = $$(".thumb")[cur]; if (t) { const r = t.getBoundingClientRect(), br = $("#thumbs").getBoundingClientRect();
      if (r.top < br.top || r.bottom > br.bottom) $("#thumbs").scrollTop += r.top - br.top - 40; }
  }
}

// top bar of the viewer (left: undo/OCR, right: context)
function renderVbar() {          // the search sits in the top bar (Mirko, 10.12.2026): only on with a document open
  $(".top .search").classList.toggle("off", !D());
}

// ---------- search ----------
async function doSearch() {
  const d = D(); const q = $("#q").value.trim();
  S.hits = []; S.hit = -1;
  if (q) {
    const bySrc = {};
    for (const s of new Set(d.items.map((i) => i.src))) bySrc[s] = (await api(`/api/src/${s}/search?q=${encodeURIComponent(q)}`).catch(() => ({ hits: [] }))).hits;
    d.items.forEach((it, i) => {
      const info = d.srcInfo[it.src]; const p = info && info.pages[it.page];
      for (const h of bySrc[it.src] || []) if (h.page === it.page) S.hits.push({ i, rect: it.rot && p ? rotRect(h.rect, p.w, p.h, it.rot) : h.rect });
    });
  }
  $("#qn").textContent = q ? (S.hits.length ? `${S.hit + 1}/${formatNumber(S.hits.length)}` : "0") : "";
  $$(".page").forEach(drawHits);
  if (S.hits.length) gotoHit(0);
}
function gotoHit(n) {
  if (!S.hits.length) return;
  S.hit = (n + S.hits.length) % S.hits.length;
  const h = S.hits[S.hit];
  $("#qn").textContent = `${S.hit + 1}/${formatNumber(S.hits.length)}`;
  scrollToPage(h.i, Math.max(0, h.rect[1] - 80));
  $$(".page").forEach(drawHits);
  // the hit in the middle of the window (from the hit itself, not from page offsets)
  const cur = $(".hit.cur"), host = $("#pages");
  if (cur) {
    const r = cur.getBoundingClientRect(), hr = host.getBoundingClientRect();
    host.scrollTop += (r.top + r.height / 2) - (hr.top + host.clientHeight / 2);
    host.scrollLeft += Math.min(0, r.left - hr.left - 40) + Math.max(0, r.right - (hr.left + host.clientWidth) + 40);
  }
}
function drawHits(pg) {
  $$(".hit", pg).forEach((x) => x.remove());
  const sc = scale(); const i = +pg.dataset.i;
  S.hits.forEach((h, n) => {
    if (h.i !== i) return;
    const e = document.createElement("div");
    e.className = "hit" + (n === S.hit ? " cur" : "");
    e.style.cssText = `left:${h.rect[0] * sc}px;top:${h.rect[1] * sc}px;width:${(h.rect[2] - h.rect[0]) * sc}px;height:${(h.rect[3] - h.rect[1]) * sc}px`;
    pg.appendChild(e);
  });
}

// ---------- OCR ----------
// pages without text (scans) get recognized in the background, no button and no questions
const ocrStarted = new Set();
async function autoOcr() {
  if (autoOcr.busy) return;
  autoOcr.busy = true;
  try {
    for (;;) {
      const want = (x, s) => x.srcInfo[s] && x.srcInfo[s].needsOcr && !ocrStarted.has(s);
      const d = S.docs.find((x) => x.items.some((i) => want(x, i.src)));
      if (!d) break;
      const src = d.items.map((i) => i.src).find((s) => want(d, s));
      ocrStarted.add(src);
      const r = await api("/api/ocr/" + src, { body: {} }).catch(() => null);
      if (!r) continue;
      for (;;) {
        await new Promise((res) => setTimeout(res, 800));
        const st = await api(`/api/ocr/${src}/status`).catch(() => ({ state: "greška" }));
        $("#fMid").textContent = st.state === "radi" ? `Recognizing text ${formatPercent(st.total ? st.done / st.total : 0)}` : "";
        if (st.state !== "radi") break;
      }
      const info = await api("/api/src/" + src).catch(() => null);
      for (const x of S.docs) if (info && x.srcInfo[src]) x.srcInfo[src] = info;
      for (const k of [...textCache.keys()]) if (k.startsWith(src + ":")) textCache.delete(k);
      const cur = D();
      if (cur && S.mode === "read") $$(".page").forEach((pg) => {     // fresh text layer, page stays where it is
        const it = cur.items[+pg.dataset.i];
        if (it && it.src === src && pg.dataset.filled) { $$(".tl", pg).forEach((x) => x.remove()); buildTextLayer(pg, it); }
      });
      persist();
    }
  } finally { autoOcr.busy = false; $("#fMid").textContent = ""; }
}
function showProgress(text) {
  const ov = document.createElement("div"); ov.className = "vd-overlay";
  ov.innerHTML = `<div class="vd-card"><p class="vd-text"></p><div class="prog"><i></i></div></div>`;
  $(".vd-text", ov).textContent = text;
  document.body.appendChild(ov);
  return { set: (f) => ($("i", ov).style.transform = `scaleX(${Math.max(0, Math.min(1, f))})`), close: () => ov.remove() };
}

// ---------- edit: panel ----------
const TOOLS = [
  ["select", "pointer", "Move and resize"], ["text", "text", "Add text"], ["fix", "cursor", "Edit text"],
  ["mark", "mark", "Highlight"], ["shape", "shapes", "Shape"], ["image", "photo", "Image"], ["form", "form", "Fill form"],
];
function setTool(t) {
  if (t === "image") { $("#fileImg").click(); return; }
  S.tool = t; S.sel = null; S.cropMode = false;
  document.body.className = `mode-${S.mode} tool-${S.tool}`;
  renderPanel(); refreshOverlays();
}
function hasForms(d) { return d.items.some((it) => { const p = d.srcInfo[it.src] && d.srcInfo[it.src].pages[it.page]; return p && p.forms; }); }
function renderPanel() {
  const d = D(); const P = $("#panel");
  P.hidden = S.mode !== "edit";
  if (P.hidden) return;
  P.innerHTML = "";
  for (const [k, ic, label] of TOOLS) {
    if (k === "form" && !hasForms(d)) continue;
    const b = document.createElement("button");
    b.className = "tool" + (S.tool === k ? " on" : "");
    b.innerHTML = icon(ic) + label;
    b.onclick = () => setTool(k);
    P.appendChild(b);
  }
  const o = selObj();
  const kind = o ? o.type : S.tool;
  const box = document.createElement("div"); box.className = "props";
  if (kind === "text" || kind === "fix") propsText(box, o || S.def.text);
  else if (kind === "shape") propsShape(box, o || S.def.shape, !o);
  else if (kind === "mark") propsMark(box, o || S.def.mark);
  else if (kind === "image" && o) propsImage(box, o);
  if (box.childElementCount) { P.appendChild(sep()); P.appendChild(box); }
  if (o) {
    P.appendChild(sep());
    const r = row(2);
    r.appendChild(btn(icon("copy") + "Duplicate", () => dupObj(), "txt"));
    r.appendChild(btn(icon("trash") + "Delete", () => delObj(), "txt"));
    P.appendChild(r);
  }
}
const sep = () => Object.assign(document.createElement("div"), { className: "sep" });
function row(n) { const r = document.createElement("div"); r.className = "row"; r.style.setProperty("--n", n); return r; }
function btn(html, fn, cls = "", label) {
  const b = document.createElement("button"); b.innerHTML = html; if (cls) b.className = cls;
  if (label) b.setAttribute("aria-label", label);
  b.onclick = fn; return b;
}
function lbl(text, right = "") { const l = document.createElement("div"); l.className = "lbl"; l.innerHTML = `<span>${text}</span><span>${right}</span>`; return l; }

// change a property of the selected object (and remember it as the default for new ones)
function setProp(target, k, v, defKey) {
  const o = selObj();
  if (o) { commit(); o[k] = v; if (defKey && k in S.def[defKey]) S.def[defKey][k] = v; refreshObj(o); }
  else target[k] = v;
  renderPanel();
}
function propsText(box, t) {
  box.appendChild(fontButton(t.font || S.defFont, (f) => setProp(t, "font", f, "text")));
  const r = row(2);
  r.appendChild(stepper(t.size, 4, 200, 1, (v) => setProp(t, "size", v, "text"), " pt", t.size % 1 ? 1 : 0));
  r.appendChild(stepper(t.lineHeight, 0.8, 3, 0.1, (v) => setProp(t, "lineHeight", Math.round(v * 10) / 10, "text"), "", 1));
  box.appendChild(r);
  const r2 = row(4);
  for (const [k, txt, st] of [["bold", "B", "font-weight:700"], ["italic", "I", "font-style:italic;font-family:Georgia,serif"],
    ["underline", "U", "text-decoration:underline"], ["strike", "S", "text-decoration:line-through"]]) {
    const b = btn(`<span style="${st}">${txt}</span>`, () => setProp(t, k, !t[k], "text"), t[k] ? "on" : "",
      { bold: "Bold", italic: "Italic", underline: "Underline", strike: "Strikethrough" }[k]);
    r2.appendChild(b);
  }
  for (const [a, ic, lab] of [["left", "al-left", "Left"], ["center", "al-center", "Center"], ["right", "al-right", "Right"], ["justify", "al-just", "Justify"]])
    r2.appendChild(btn(icon(ic), () => setProp(t, "align", a, "text"), t.align === a ? "on" : "", lab));
  box.appendChild(r2);
  box.appendChild(colorPick(COLORS, t.color, (c) => setProp(t, "color", c, "text")));
}
function propsShape(box, s, chooseKind) {
  if (chooseKind || selObj()) {
    const r = row(4); const cur = selObj() ? selObj().kind : S.shapeKind;
    for (const [k, ic, lab] of [["rect", "square", "Rectangle"], ["ellipse", "circle", "Ellipse"], ["line", "line", "Line"], ["arrow", "arrow", "Arrow"]])
      r.appendChild(btn(icon(ic), () => { if (selObj()) setProp(s, "kind", k); else { S.shapeKind = k; renderPanel(); } }, cur === k ? "on" : "", lab));
    box.appendChild(r);
  }
  box.appendChild(lbl("Line"));
  box.appendChild(colorPick(COLORS, s.stroke, (c) => setProp(s, "stroke", c, "shape"), true));
  const k = selObj() ? selObj().kind : S.shapeKind;
  if (k === "rect" || k === "ellipse") {
    box.appendChild(lbl("Fill"));
    box.appendChild(colorPick(COLORS, s.fill, (c) => setProp(s, "fill", c, "shape"), true));
  }
  box.appendChild(lbl("Width"));
  box.appendChild(stepper(s.width, 0.5, 40, 0.5, (v) => setProp(s, "width", v, "shape"), " pt", 1));
  box.appendChild(lbl("Opacity", formatPercent(s.opacity)));
  box.appendChild(slider(s.opacity, 0.05, 1, (v) => setProp(s, "opacity", v, "shape")));
}
function propsMark(box, m) {
  box.appendChild(lbl("Color"));
  box.appendChild(colorPick(MARKS, m.color, (c) => setProp(m, "color", c, "mark")));
}
function propsImage(box, o) {
  const r = row(2);
  const keep = () => o.keep !== false;
  r.appendChild(numField("Width", o.w / 72 * 25.4, (mm) => { commit(); const nw = mm / 25.4 * 72; if (keep()) o.h *= nw / o.w; o.w = nw; refreshObj(o); renderPanel(); }));
  r.appendChild(numField("Height", o.h / 72 * 25.4, (mm) => { commit(); const nh = mm / 25.4 * 72; if (keep()) o.w *= nh / o.h; o.h = nh; refreshObj(o); renderPanel(); }));
  box.appendChild(r);
  box.appendChild(check("Keep proportions", keep(), (v) => { o.keep = v; persist(); }));
  const r2 = row(5);
  r2.appendChild(btn(icon("crop"), () => { S.cropMode = !S.cropMode; refreshObj(o); renderPanel(); }, S.cropMode ? "on" : "", "Crop"));
  r2.appendChild(btn(icon("rot-r"), () => setProp(o, "angle", ((o.angle || 0) + 90) % 360), "", "Rotate 90°"));
  r2.appendChild(btn(icon("flip-h"), () => setProp(o, "flipH", !o.flipH), o.flipH ? "on" : "", "Flip horizontal"));
  r2.appendChild(btn(icon("flip-v"), () => setProp(o, "flipV", !o.flipV), o.flipV ? "on" : "", "Flip vertical"));
  r2.appendChild(btn(icon("layers"), () => setProp(o, "behind", !o.behind), o.behind ? "on" : "", "Behind text"));
  box.appendChild(r2);
  box.appendChild(lbl("Angle", formatNumber(Math.round(o.angle || 0)) + "°"));
  box.appendChild(slider((o.angle || 0) / 360, 0, 1, (v) => setProp(o, "angle", Math.round(v * 360) % 360), true));
  box.appendChild(lbl("Opacity", formatPercent(o.opacity ?? 1)));
  box.appendChild(slider(o.opacity ?? 1, 0.05, 1, (v) => setProp(o, "opacity", v)));
  box.appendChild(check("On all pages", !!o.allPages, (v) => setProp(o, "allPages", v)));
  box.appendChild(btn(icon("refresh") + "Replace image", () => { S.replaceImg = o.id; $("#fileImg").click(); }, "txt"));
}

// small controls
function stepper(v, min, max, step, cb, unit = "", dec = 0) {
  const w = document.createElement("div"); w.className = "stepper";
  w.innerHTML = `<button aria-label="Less">${icon("minus")}</button><input><button aria-label="More">${icon("plus")}</button>`;
  const inp = $("input", w);
  inp.value = formatNumber(v, dec) + unit;
  const set = (n) => { n = Math.max(min, Math.min(max, n)); cb(Math.round(n * 100) / 100); };
  const btns = $$("button", w);
  btns[0].onclick = () => set(v - step); btns[1].onclick = () => set(v + step);
  inp.onchange = () => { const n = parseFloat(inp.value.replace(/,/g, "")); if (!isNaN(n)) set(n); else inp.value = formatNumber(v, dec) + unit; };
  inp.onfocus = () => inp.select();
  return w;
}
function numField(label, v, cb) {
  const f = document.createElement("label"); f.className = "field";
  f.innerHTML = `${label}<input>`;
  const inp = $("input", f); inp.value = formatNumber(v, 0) + " mm";
  inp.onchange = () => { const n = parseFloat(inp.value.replace(/,/g, "")); if (n > 0) cb(n); };
  inp.onfocus = () => inp.select();
  return f;
}
function check(text, on, cb) {
  const l = document.createElement("label"); l.className = "check";
  l.innerHTML = `<input type="checkbox"${on ? " checked" : ""}>${text}`;
  $("input", l).onchange = (e) => cb(e.target.checked);
  return l;
}
function slider(v, min, max, cb, raw = false) {
  const s = document.createElement("div"); s.className = "slider";
  const f = (x) => (raw ? x : (x - min) / (max - min));
  s.innerHTML = `<div class="fill" style="width:${f(v) * 100}%"></div><div class="knob" style="left:${f(v) * 100}%"></div>`;
  s.onmousedown = (e) => {
    const r = s.getBoundingClientRect();
    const val = (ev) => { const k = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); return raw ? k : min + k * (max - min); };
    const show = (x) => { const k = raw ? x : (x - min) / (max - min); $(".fill", s).style.width = k * 100 + "%"; $(".knob", s).style.left = k * 100 + "%"; };
    let cur = val(e); show(cur);
    const mv = (ev) => { cur = val(ev); show(cur); };
    const up = () => { removeEventListener("mousemove", mv); removeEventListener("mouseup", up); cb(Math.round(cur * 100) / 100); };
    addEventListener("mousemove", mv); addEventListener("mouseup", up);
  };
  return s;
}
function colorPick(list, cur, cb, allowNone = false) {
  const w = document.createElement("div"); w.className = "swatches";
  if (allowNone) w.appendChild(Object.assign(btn("", () => cb(""), "sw none" + (!cur ? " on" : ""), "No color")));
  for (const c of list) { const b = btn("", () => cb(c), "sw" + (c.toLowerCase() === (cur || "").toLowerCase() ? " on" : ""), c); b.style.background = c; w.appendChild(b); }
  const hex = document.createElement("input"); hex.className = "hex"; hex.value = cur || ""; hex.placeholder = "#000000";
  hex.onchange = () => { const v = hex.value.trim(); if (/^#?[0-9a-f]{6}$/i.test(v)) cb(v.startsWith("#") ? v : "#" + v); else hex.value = cur || ""; };
  w.appendChild(hex);
  return w;
}

// custom dropdown menu (UI4)
function openMenu(anchor, items, { search = false, width, render } = {}) {
  closeMenu();
  const m = document.createElement("div"); m.className = "menu";
  const r = anchor.getBoundingClientRect();
  m.style.left = Math.min(r.left, innerWidth - (width || r.width) - 8) + "px";
  m.style.minWidth = (width || r.width) + "px";
  const below = innerHeight - r.bottom > 300;
  if (below) m.style.top = r.bottom + 4 + "px"; else m.style.bottom = innerHeight - r.top + 4 + "px";
  const list = document.createElement("div"); list.className = "mlist";
  let inp = null;
  if (search) { inp = document.createElement("input"); inp.placeholder = "Search"; m.appendChild(inp); }
  m.appendChild(list);
  const fill = (q = "") => {
    list.innerHTML = "";
    for (const it of items) {
      if (q && !it.label.toLowerCase().includes(q.toLowerCase())) continue;
      const b = document.createElement("button"); b.className = "mi" + (it.on ? " on" : "");
      b.innerHTML = it.html || esc(it.label);
      b.onclick = () => { closeMenu(); it.fn(); };
      if (render) render(b, it);
      list.appendChild(b);
    }
  };
  fill();
  if (inp) inp.oninput = () => fill(inp.value);
  document.body.appendChild(m);
  openMenu.el = m;
  setTimeout(() => { addEventListener("mousedown", openMenu.out = (e) => { if (!m.contains(e.target)) closeMenu(); }); if (inp) inp.focus();
    const on = $(".mi.on", list); if (on) on.scrollIntoView({ block: "center" }); });
  return m;
}
function closeMenu() { if (openMenu.el) { openMenu.el.remove(); openMenu.el = null; removeEventListener("mousedown", openMenu.out); } }

// fonts
const loadedFonts = new Map();
function fontFamily(name) { return `"PF ${name}", sans-serif`; }
function loadFont(name, style = "r") {
  const k = name + "|" + style;
  if (loadedFonts.has(k) || !name) return;
  const f = S.fonts.find((x) => x.name === name);
  if (!f) return;
  const st = f.styles.includes(style) ? style : "r";
  const ff = new FontFace(`PF ${name}`, `url(/api/font?name=${encodeURIComponent(name)}&s=${st})`,
    { weight: style.includes("b") ? "700" : "400", style: style.includes("i") ? "italic" : "normal" });
  loadedFonts.set(k, ff.load().then((x) => document.fonts.add(x)).catch(() => {}));
}
function loadFontFor(o) {
  const f = o.font || S.defFont;
  loadFont(f, "r");
  if (o.bold) loadFont(f, "b"); if (o.italic) loadFont(f, "i"); if (o.bold && o.italic) loadFont(f, "bi");
}
function fontButton(cur, cb) {
  const b = document.createElement("button"); b.className = "sel-btn";
  b.innerHTML = `<span>${esc(cur)}</span>${icon("down")}`;
  loadFont(cur); $("span", b).style.fontFamily = fontFamily(cur);
  b.onclick = () => {
    const fio = new IntersectionObserver((ents) => ents.forEach((e) => { if (e.isIntersecting) { loadFont(e.target.dataset.f); e.target.style.fontFamily = fontFamily(e.target.dataset.f); fio.unobserve(e.target); } }));
    openMenu(b, S.fonts.map((f) => ({ label: f.name, on: f.name === cur, fn: () => cb(f.name) })), {
      search: true, width: 280, render: (el, it) => { el.dataset.f = it.label; el.style.fontSize = "15px"; fio.observe(el); },
    });
  };
  return b;
}

// ---------- edit: objects on pages ----------
function selObj() {
  const d = D(); if (!d || !S.sel) return null;
  for (const list of Object.values(d.objects)) { const o = list.find((x) => x.id === S.sel); if (o) return o; }
  return null;
}
function objUid(o) { const d = D(); for (const [u, l] of Object.entries(d.objects)) if (l.includes(o)) return u; return null; }
function refreshOverlays() { $$(".page").forEach((pg) => { if (pg.dataset.filled) buildOverlay(pg); }); }
function select(id) {
  S.sel = id; S.cropMode = false;
  $$(".obj").forEach((e) => { const on = e.dataset.id === id; e.classList.toggle("sel", on); if (!on) $$(".h", e).forEach((h) => h.remove()); });
  const o = selObj(); if (o) refreshObj(o);
  renderPanel();
}
function buildOverlay(pg) {
  $$(".ol,.fld", pg).forEach((x) => x.remove());
  const d = D(); const it = d.items[+pg.dataset.i];
  const ol = document.createElement("div"); ol.className = "ol" + (S.mode === "edit" ? "" : " static");
  const img = $("img.pg", pg);
  if (img) img.after(ol); else pg.prepend(ol);
  for (const o of d.objects[it.uid] || []) ol.appendChild(objEl(o));
  for (const [u, list] of Object.entries(d.objects)) {     // images placed on every page (shown where they will be)
    if (u === it.uid) continue;
    for (const o of list) if (o.type === "image" && o.allPages) { const e = objEl(o, true); e.style.opacity = (o.opacity ?? 1) * 0.6; e.style.pointerEvents = "none"; ol.appendChild(e); }
  }
  if (S.mode !== "edit") return;
  ol.onmousedown = (e) => overlayDown(e, pg, it);
  ol.onmousemove = (e) => { if (S.tool === "fix") hoverSpan(e, pg, it); };
  ol.onmouseleave = () => $$(".spanhint", pg).forEach((x) => x.remove());
  if (S.tool === "form") buildForms(pg, it);
}
function objEl(o, ghost = false) {
  const e = document.createElement("div");
  e.className = `obj ${o.type}` + (o.id === S.sel && !ghost ? " sel" : "") + (o.id === S.sel && S.cropMode ? " crop" : "");
  e.dataset.id = o.id;
  paintObj(e, o);
  return e;
}
function refreshObj(o) {
  for (const e of $$(`.obj[data-id="${o.id}"]`)) {
    const tx = $(".tx", e);
    if (tx && document.activeElement === tx) { paintObj(e, o, true); continue; }  // typing: keep the caret
    const n = objEl(o, !!e.style.pointerEvents);
    if (e.style.pointerEvents) { n.style.opacity = e.style.opacity; n.style.pointerEvents = "none"; }
    e.replaceWith(n);
  }
}
function paintObj(e, o, keepText = false) {
  const sc = scale();
  let x = o.x, y = o.y, w = o.w, h = o.h;
  if (o.type === "shape" && (o.kind === "line" || o.kind === "arrow")) { x = Math.min(o.x, o.x + o.w); y = Math.min(o.y, o.y + o.h); w = Math.abs(o.w); h = Math.abs(o.h); }
  e.style.left = x * sc + "px"; e.style.top = y * sc + "px"; e.style.width = Math.max(w, 1) * sc + "px";
  if (o.type !== "text" && o.type !== "fix") e.style.height = Math.max(h, 1) * sc + "px"; else e.style.minHeight = h * sc + "px";
  if (o.type === "text" || o.type === "fix") {
    loadFontFor(o);
    let tx = $(".tx", e);
    if (!tx) { tx = document.createElement("div"); tx.className = "tx"; tx.spellcheck = false; e.appendChild(tx); }
    if (!keepText) tx.textContent = o.text;
    const deco = [o.underline && "underline", o.strike && "line-through"].filter(Boolean).join(" ") || "none";
    tx.style.cssText = `font-family:${fontFamily(o.font || S.defFont)};font-size:${o.size * sc}px;line-height:${o.lineHeight};color:${o.color};` +
      `font-weight:${o.bold ? 700 : 400};font-style:${o.italic ? "italic" : "normal"};text-decoration:${deco};text-align:${o.align}`;
    tx.contentEditable = o.id === S.sel ? "plaintext-only" : "false";
  } else if (o.type === "image") {
    e.style.transform = o.angle ? `rotate(${o.angle}deg)` : "";
    e.style.opacity = o.opacity ?? 1;
    e.style.mixBlendMode = o.behind ? "multiply" : "";
    const c = o.crop || { l: 0, t: 0, r: 0, b: 0 };
    const fw = o.w / (1 - c.l - c.r), fh = o.h / (1 - c.t - c.b);
    e.innerHTML = `<div class="clip"><img alt="" src="/api/image/${o.img}"></div>`;
    const im = $("img", e);
    im.style.cssText = `width:${fw * sc}px;height:${fh * sc}px;left:${-c.l * fw * sc}px;top:${-c.t * fh * sc}px;` +
      `transform:scale(${o.flipH ? -1 : 1},${o.flipV ? -1 : 1})`;
  } else if (o.type === "shape") {
    const sw = o.width * sc;
    const st = o.stroke ? `stroke="${o.stroke}" stroke-width="${sw}"` : 'stroke="none"';
    const fill = o.fill || "none";
    let svg = "";
    const W = Math.abs(o.w) * sc, H = Math.abs(o.h) * sc;
    if (o.kind === "rect") svg = `<rect x="0" y="0" width="${W}" height="${H}" fill="${fill}" ${st} stroke-linejoin="round"/>`;
    else if (o.kind === "ellipse") svg = `<ellipse cx="${W / 2}" cy="${H / 2}" rx="${W / 2}" ry="${H / 2}" fill="${fill}" ${st}/>`;
    else {
      const x1 = o.w >= 0 ? 0 : W, y1 = o.h >= 0 ? 0 : H, x2 = o.w >= 0 ? W : 0, y2 = o.h >= 0 ? H : 0;
      svg = `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${st} stroke-linecap="round"/>`;
      if (o.kind === "arrow") {
        const a = Math.atan2(y2 - y1, x2 - x1), ln = Math.max(9, o.width * 4) * sc;
        const p = (d) => `${x2 - ln * Math.cos(a + d)},${y2 - ln * Math.sin(a + d)}`;
        svg += `<polyline points="${p(0.45)} ${x2},${y2} ${p(-0.45)}" fill="none" ${st} stroke-linecap="round" stroke-linejoin="round"/>`;
      }
    }
    e.innerHTML = `<svg width="${W}" height="${H}" style="opacity:${o.opacity ?? 1}">${svg}</svg>`;
  } else if (o.type === "mark") {
    e.style.background = o.color; e.style.opacity = o.opacity ?? 0.4;
  }
  $$(".h", e).forEach((h) => h.remove());
  if (o.id === S.sel && !e.style.pointerEvents && S.mode === "edit") addHandles(e, o);
}
function addHandles(e, o) {
  const line = o.type === "shape" && (o.kind === "line" || o.kind === "arrow");
  let hs = line ? [] : (o.type === "text" || o.type === "fix") ? ["w", "e"] : ["nw", "n", "ne", "e", "se", "s", "sw", "w"];
  if (o.type === "image" && !S.cropMode) hs = hs.concat("rot");
  for (const k of hs) { const h = document.createElement("div"); h.className = "h " + k; h.dataset.h = k; e.appendChild(h); }
  if (line) {
    const sc = scale();
    for (const [k, px, py] of [["p1", o.w >= 0 ? 0 : -o.w, o.h >= 0 ? 0 : -o.h], ["p2", o.w >= 0 ? o.w : 0, o.h >= 0 ? o.h : 0]]) {
      const h = document.createElement("div"); h.className = "h"; h.dataset.h = k;
      h.style.cssText = `left:${px * sc - 5}px;top:${py * sc - 5}px;cursor:move`;
      e.appendChild(h);
    }
  }
}
function pagePoint(e, pg) { const r = pg.getBoundingClientRect(), sc = scale(); return [(e.clientX - r.left) / sc, (e.clientY - r.top) / sc]; }
function addObj(uid, o) {
  const d = D();
  // an empty new text box is not an undo step until something is typed into it
  // so is a line picked in "Edit text": it changes the document only once its text or look is changed
  if ((o.type === "text" && !o.text) || o.type === "fix") Object.defineProperty(o, "_fresh", { value: true, writable: true, enumerable: false });
  else commit(d);
  o.id = o.id || newUid();
  (d.objects[uid] = d.objects[uid] || []).push(o);
  S.sel = o.id;
  const pg = $(`.page[data-uid="${uid}"]`); if (pg) buildOverlay(pg);
  if (o.type === "image" && o.allPages) refreshOverlays();
  renderPanel(); renderVbar();
  return o;
}
function delObj() {
  const o = selObj(); if (!o) return;
  const d = D(); commit(d);
  const u = objUid(o); d.objects[u] = d.objects[u].filter((x) => x !== o);
  S.sel = null; refreshOverlays(); renderPanel(); renderVbar();
}
function dupObj() {
  const o = selObj(); if (!o) return;
  const c = JSON.parse(JSON.stringify(o)); c.id = newUid(); c.x += 12; c.y += 12;
  if (c.type === "fix") { c.type = "text"; delete c.orig; }
  addObj(objUid(o), c);
}
function focusText(o) {
  requestAnimationFrame(() => {
    const tx = $(`.obj[data-id="${o.id}"] .tx`); if (!tx) return;
    tx.contentEditable = "plaintext-only"; tx.focus();
    const r = document.createRange(); r.selectNodeContents(tx); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
  });
}
function overlayDown(e, pg, it) {
  if (e.button !== 0) return;
  const d = D(); const objE = e.target.closest(".obj"); const handle = e.target.closest(".h");
  if (objE && !objE.style.pointerEvents) {
    const o = (d.objects[it.uid] || []).find((x) => x.id === objE.dataset.id); if (!o) return;
    if ((o.type === "text" || o.type === "fix") && o.id === S.sel && e.target.closest(".tx") && !handle) return; // caret
    e.preventDefault();
    const wasSel = o.id === S.sel;
    if (!wasSel) select(o.id);
    dragObj(e, pg, o, handle ? handle.dataset.h : "move", wasSel);
    return;
  }
  const [px, py] = pagePoint(e, pg);
  if (S.tool === "text") {
    e.preventDefault();
    const t = S.def.text;
    const o = addObj(it.uid, { type: "text", x: px, y: py - t.size * 0.6, w: 220, h: t.size * t.lineHeight + 2, text: "", ...t, font: t.font || S.defFont });
    focusText(o);
  } else if (S.tool === "fix") {
    e.preventDefault();
    fixAt(px, py, pg, it);
  } else if (S.tool === "mark" || S.tool === "shape") {
    e.preventDefault();
    drawDraft(e, pg, it, px, py);
  } else if (S.sel) {
    select(null);
  }
}
function dragObj(e, pg, o, mode, wasSel = true) {
  const sc = scale(); const x0 = e.clientX, y0 = e.clientY;
  const start = JSON.parse(JSON.stringify(o)); let moved = false;
  const el = () => $(`.obj[data-id="${o.id}"]`, pg);
  const mv = (ev) => {
    const dx = (ev.clientX - x0) / sc, dy = (ev.clientY - y0) / sc;
    if (!moved && Math.abs(dx) + Math.abs(dy) < 2 / sc) return;
    if (!moved) { moved = true; commit(); }
    if (mode === "move") { o.x = start.x + dx; o.y = start.y + dy; }
    else if (mode === "p1") { o.x = start.x + dx; o.y = start.y + dy; o.w = start.w - dx; o.h = start.h - dy; }
    else if (mode === "p2") { o.w = start.w + dx; o.h = start.h + dy; }
    else if (mode === "rot") {
      const r = pg.getBoundingClientRect(); const cx = r.left + (o.x + o.w / 2) * sc, cy = r.top + (o.y + o.h / 2) * sc;
      let a = Math.atan2(ev.clientY - cy, ev.clientX - cx) * 180 / Math.PI + 90;
      if (ev.shiftKey) a = Math.round(a / 15) * 15;
      o.angle = Math.round((a + 360) % 360);
    } else resizeObj(o, start, mode, dx, dy, ev.shiftKey);
    const n = el(); if (n) paintObj(n, o, true);
  };
  const up = () => {
    removeEventListener("mousemove", mv); removeEventListener("mouseup", up);
    if (moved) { persist(); if (o.type === "image" && o.allPages) refreshOverlays(); renderPanel(); }
    // first click only selects (Delete removes the box); a click on a selected box starts typing
    else if ((o.type === "text" || o.type === "fix") && wasSel) focusText(o);
  };
  addEventListener("mousemove", mv); addEventListener("mouseup", up);
}
function resizeObj(o, s, mode, dx, dy, shift) {
  const keep = o.type === "image" && o.keep !== false && !S.cropMode ? !shift : shift;
  let { x, y, w, h } = s;
  if (mode.includes("e")) w = s.w + dx;
  if (mode.includes("w")) { w = s.w - dx; x = s.x + dx; }
  if (mode.includes("s")) h = s.h + dy;
  if (mode.includes("n")) { h = s.h - dy; y = s.y + dy; }
  if (keep && mode.length === 2) {
    const k = Math.max(w / s.w, h / s.h); const nw = s.w * k, nh = s.h * k;
    if (mode.includes("w")) x = s.x + s.w - nw; if (mode.includes("n")) y = s.y + s.h - nh;
    w = nw; h = nh;
  }
  if (w < 4 || h < 4) return;
  if (o.type === "image" && S.cropMode) {        // cropping: the picture stays, the window into it changes
    const c = { ...(s.crop || { l: 0, t: 0, r: 0, b: 0 }) };
    const fw = s.w / (1 - c.l - c.r), fh = s.h / (1 - c.t - c.b);
    if (mode.includes("e")) c.r = Math.max(0, c.r - (w - s.w) / fw);
    if (mode.includes("w")) c.l = Math.max(0, c.l - (w - s.w) / fw);
    if (mode.includes("s")) c.b = Math.max(0, c.b - (h - s.h) / fh);
    if (mode.includes("n")) c.t = Math.max(0, c.t - (h - s.h) / fh);
    if (c.l + c.r > 0.95 || c.t + c.b > 0.95) return;
    o.crop = c; o.w = fw * (1 - c.l - c.r); o.h = fh * (1 - c.t - c.b);
    o.x = mode.includes("w") ? s.x + s.w - o.w : s.x; o.y = mode.includes("n") ? s.y + s.h - o.h : s.y;
    return;
  }
  Object.assign(o, { x, y, w, h });
}
function drawDraft(e, pg, it, px, py) {
  const sc = scale(); const dr = document.createElement("div"); dr.className = "draft"; pg.appendChild(dr);
  let qx = px, qy = py;
  const mv = (ev) => {
    [qx, qy] = pagePoint(ev, pg);
    dr.style.cssText = `left:${Math.min(px, qx) * sc}px;top:${Math.min(py, qy) * sc}px;width:${Math.abs(qx - px) * sc}px;height:${Math.abs(qy - py) * sc}px`;
  };
  const up = () => {
    removeEventListener("mousemove", mv); removeEventListener("mouseup", up); dr.remove();
    const w = qx - px, h = qy - py;
    if (Math.abs(w) < 3 && Math.abs(h) < 3) return;
    if (S.tool === "mark") addObj(it.uid, { type: "mark", x: Math.min(px, qx), y: Math.min(py, qy), w: Math.abs(w), h: Math.abs(h), ...S.def.mark });
    else {
      const k = S.shapeKind;
      const base = { type: "shape", kind: k, ...S.def.shape };
      if (k === "line" || k === "arrow") addObj(it.uid, { ...base, x: px, y: py, w, h });
      else addObj(it.uid, { ...base, x: Math.min(px, qx), y: Math.min(py, qy), w: Math.abs(w), h: Math.abs(h) });
    }
  };
  addEventListener("mousemove", mv); addEventListener("mouseup", up);
}
async function spanAt(px, py, it) {
  if (it.rot) return null;
  const t = await getText(it);
  return (t.lines || t.spans).find((s) => px >= s.bbox[0] - 1 && px <= s.bbox[2] + 1 && py >= s.bbox[1] - 1 && py <= s.bbox[3] + 1) || null;
}
async function hoverSpan(e, pg, it) {
  const [px, py] = pagePoint(e, pg);
  const s = await spanAt(px, py, it);
  let h = $(".spanhint", pg);
  if (!s) { if (h) h.remove(); return; }
  if (!h) { h = document.createElement("div"); h.className = "spanhint"; pg.appendChild(h); }
  const sc = scale();
  h.style.cssText = `left:${s.bbox[0] * sc - 2}px;top:${s.bbox[1] * sc - 2}px;width:${(s.bbox[2] - s.bbox[0]) * sc + 4}px;height:${(s.bbox[3] - s.bbox[1]) * sc + 4}px`;
}
async function fixAt(px, py, pg, it) {
  const s = await spanAt(px, py, it);
  if (!s) { if (it.rot) toast("Edit text works on pages not rotated in Pages. Save and try again."); else if (S.sel) select(null); return; }
  // a line that runs top-to-bottom on screen (sideways text, a /Rotate 90 page) would be redacted only in
  // part and rewritten horizontally over its neighbours (QA 27.11.2026): not editable
  if (s.vertical) { toast("Edit text works on horizontal lines only."); return; }
  const used = (D().objects[it.uid] || []).some((o) => o.type === "fix" && o.orig.join() === s.bbox.join());
  if (used) return;
  $$(".spanhint", pg).forEach((x) => x.remove());
  const o = addObj(it.uid, {
    type: "fix", orig: s.bbox, x: s.bbox[0], y: s.bbox[1], w: s.bbox[2] - s.bbox[0] + 4, h: s.bbox[3] - s.bbox[1],
    text: s.text, font: s.font || S.defFont, size: s.size, color: s.color, bold: s.bold, italic: s.italic,
    underline: false, strike: false, align: "left", lineHeight: 1.15,
  });
  Object.defineProperty(o, "_start", { value: o.text, writable: true, enumerable: false });
  focusText(o);
  // many PDFs map letters wrongly (č shown, c extracted): take the text as it looks (OCR of the line)
  const q = `x0=${s.bbox[0]}&y0=${s.bbox[1]}&x1=${s.bbox[2]}&y1=${s.bbox[3]}&text=${encodeURIComponent(s.text)}`;
  const r = await api(`/api/src/${it.src}/page/${it.page}/fixtext?${q}`).catch(() => null);
  if (r && r.text && r.text !== o.text && o.text === s.text) {
    o.text = r.text; o._start = r.text; persist();
    const tx = $(`.obj[data-id="${o.id}"] .tx`);
    if (tx) { tx.textContent = o.text; if (document.activeElement === tx) focusText(o); }
  }
}
// typing into text boxes
document.addEventListener("focusin", (e) => {
  const tx = e.target.closest && e.target.closest(".tx"); if (!tx) return;
  const o = selObj(); if (o && !o._fresh && !tx.dataset.committed) { commit(); tx.dataset.committed = "1"; }
});
document.addEventListener("input", (e) => {
  const tx = e.target.closest && e.target.closest(".tx"); if (!tx) return;
  const o = selObj(); if (!o) return;
  if (o._fresh) {          // first letter in a new box: the undo step is "before this box existed"
    const d = D(); const x = JSON.parse(snapshot(d));
    for (const k in x.objects) x.objects[k] = x.objects[k].filter((y) => y.id !== o.id);
    d.hist.push(JSON.stringify(x)); d.fut = []; d.dirty = true; o._fresh = false; tx.dataset.committed = "1"; renderChrome();
  }
  o.text = tx.innerText.replace(/\n$/, "");
  const sc = scale(); o.h = Math.max(o.h, tx.offsetHeight / sc);
  if (o.type === "fix") { o.w = Math.max(o.orig[2] - o.orig[0], tx.scrollWidth / sc + 2); tx.parentElement.style.width = o.w * sc + "px"; }
  persist();
});
document.addEventListener("focusout", (e) => {
  const tx = e.target.closest && e.target.closest(".tx"); if (!tx) return;
  delete tx.dataset.committed;
  const id = tx.closest(".obj") && tx.closest(".obj").dataset.id;
  const d = D(); if (!d || !id) return;
  const sc = scale();
  for (const [u, list] of Object.entries(d.objects)) {
    const o = list.find((x) => x.id === id); if (!o) continue;
    if ((o.type === "text" && !o.text.trim()) || (o.type === "fix" && o._fresh && o.text === o._start)) {
      // "Add text" with nothing typed, or a line picked in "Edit text" and left as it was: nothing stays
      // on the page, no undo step, the document is not changed
      d.objects[u] = list.filter((x) => x !== o);
      if (S.sel === o.id) S.sel = null;
      const el = $(`.obj[data-id="${o.id}"]`); if (el) el.remove();
      renderPanel(); renderChrome(); persist();
    } else if (o.type === "text" || o.type === "fix") { o.h = tx.offsetHeight / sc; persist(); }
  }
});

// forms
async function buildForms(pg, it) {
  const k = it.src + ":" + it.page;
  if (!formCache.has(k)) formCache.set(k, api(`/api/src/${it.src}/page/${it.page}/forms`).then((r) => r.fields).catch(() => []));
  const fill = pg.dataset.filled;
  const fields = await formCache.get(k);
  if (!pg.isConnected || it.rot || pg.dataset.filled !== fill) return;
  const d = D(); const vals = (d.forms[it.uid] = d.forms[it.uid] || {}); const sc = scale();
  for (const f of fields) {
    let el;
    const v = f.name in vals ? vals[f.name] : f.value;
    if (f.type === "RadioButton") {
      // one value per group: the chosen option's on-state (a boolean turned every option on)
      el = document.createElement("input"); el.type = "checkbox"; el.dataset.radio = f.name;
      el.checked = v === f.on || (v === true && f.value === f.on);
      el.onchange = () => {
        commit(); vals[f.name] = el.checked ? f.on : "Off"; persist();
        pg.querySelectorAll("input[data-radio]").forEach((x) => { if (x !== el && x.dataset.radio === f.name) x.checked = false; });
      };
    } else if (f.type === "CheckBox") {
      el = document.createElement("input"); el.type = "checkbox"; el.checked = v === true || (v && v !== "Off");
      el.onchange = () => { commit(); vals[f.name] = el.checked; persist(); };
    } else if (f.options && f.options.length) {
      el = document.createElement("button"); el.textContent = v || "";
      el.onclick = () => openMenu(el, f.options.map((op) => ({ label: String(Array.isArray(op) ? op[1] : op),
        fn: () => { commit(); vals[f.name] = Array.isArray(op) ? op[0] : op; el.textContent = vals[f.name]; persist(); } })));
    } else {
      el = document.createElement("input"); el.value = v || "";
      el.onchange = () => { commit(); vals[f.name] = el.value; persist(); };
    }
    el.className = "fld";
    el.style.cssText += `;left:${f.rect[0] * sc}px;top:${f.rect[1] * sc}px;width:${(f.rect[2] - f.rect[0]) * sc}px;height:${(f.rect[3] - f.rect[1]) * sc}px`;
    pg.appendChild(el);
  }
}

// images
$("#fileImg").onchange = async (e) => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  const fd = new FormData(); fd.append("file", f);
  const r = await safe(() => api("/api/image", { form: fd })); if (!r) return;
  const d = D();
  if (S.replaceImg) {
    const o = selObj(); S.replaceImg = null;
    if (o && o.type === "image") { commit(); o.img = r.id; o.h = o.w * r.h / r.w; o.crop = null; refreshObj(o); renderPanel(); }
    return;
  }
  const it = d.items[d.curPage || 0]; const [W, H] = itemDims(it);
  let w = Math.min(W * 0.5, r.w * 0.75), h = w * r.h / r.w;
  if (h > H * 0.5) { h = H * 0.5; w = h * r.w / r.h; }
  S.tool = "select"; document.body.className = `mode-${S.mode} tool-select`;
  addObj(it.uid, { type: "image", img: r.id, x: (W - w) / 2, y: (H - h) / 2, w, h, angle: 0, opacity: 1, behind: false, allPages: false, keep: true });
  scrollToPage(d.curPage || 0);
};

// ---------- pages mode (organizer) ----------
let dragFrom = null;
function srcColor(d, src) { const l = [...new Set(d.items.map((i) => i.src))]; return SRC_COLORS[l.indexOf(src) % SRC_COLORS.length]; }
function renderOrganizer() {
  const d = D(); const g = $("#ogrid");
  const keepScroll = g.scrollTop;
  g.innerHTML = "";
  const multi = new Set(d.items.map((i) => i.src)).size > 1;
  d.items.forEach((it, i) => {
    const [w, h] = itemDims(it); const k = 150 / Math.max(w, h);
    const c = document.createElement("button");
    c.className = "ocell" + (d.osel.has(it.uid) ? " on" : ""); c.draggable = true; c.dataset.i = i;
    c.innerHTML = `<div class="box"><img width="${Math.round(w * k)}" height="${Math.round(h * k)}" alt="" src="${pageImgUrl(it, 300)}"></div>` +
      `<span class="cap">${multi ? `<i class="dot" style="background:${srcColor(d, it.src)}"></i>` : ""}${i + 1}</span>`;
    c.onclick = (e) => {
      if (e.shiftKey && S.anchor != null) { const [a, b] = [Math.min(S.anchor, i), Math.max(S.anchor, i)]; for (let n = a; n <= b; n++) d.osel.add(d.items[n].uid); }
      else if (e.ctrlKey) { d.osel.has(it.uid) ? d.osel.delete(it.uid) : d.osel.add(it.uid); S.anchor = i; }
      else { const only = d.osel.size === 1 && d.osel.has(it.uid); d.osel.clear(); if (!only) d.osel.add(it.uid); S.anchor = i; }
      $$(".ocell", g).forEach((x, n) => x.classList.toggle("on", d.osel.has(d.items[n].uid))); renderFooter();
    };
    c.ondblclick = () => { d.curPage = i; setMode("read"); setTimeout(() => scrollToPage(i), 50); };
    c.ondragstart = (e) => { dragFrom = i; e.dataTransfer.effectAllowed = "move"; };
    c.ondragover = (e) => {
      if (dragFrom === null) return; e.preventDefault();
      const r = c.getBoundingClientRect(); const left = e.clientX < r.left + r.width / 2;
      $$(".ocell", g).forEach((x) => x.classList.remove("drop-l", "drop-r"));
      c.classList.add(left ? "drop-l" : "drop-r");
    };
    c.ondrop = (e) => {
      e.preventDefault(); if (dragFrom === null) return;
      const r = c.getBoundingClientRect(); let to = e.clientX < r.left + r.width / 2 ? i : i + 1;
      const moving = d.osel.has(d.items[dragFrom].uid) ? d.items.filter((x) => d.osel.has(x.uid)) : [d.items[dragFrom]];
      const before = d.items.slice(0, to).filter((x) => !moving.includes(x)).length;
      commit();
      const rest = d.items.filter((x) => !moving.includes(x));
      rest.splice(before, 0, ...moving); d.items = rest; dragFrom = null;
      renderOrganizer();
    };
    c.ondragend = () => { dragFrom = null; $$(".ocell", g).forEach((x) => x.classList.remove("drop-l", "drop-r")); };
    g.appendChild(c);
  });
  g.scrollTop = keepScroll;
  const lg = $("#olegend"); lg.innerHTML = "";
  if (multi) for (const s of new Set(d.items.map((i) => i.src))) {
    const n = d.srcInfo[s] ? d.srcInfo[s].name : "";
    lg.insertAdjacentHTML("beforeend", `<span><i class="dot" style="background:${srcColor(d, s)}"></i>${esc(n)}</span>`);
  }
  renderFooter();
}
function selectedItems(d) { return d.items.filter((x) => d.osel.has(x.uid)); }
$("#oAll").onclick = () => { const d = D(); if (d.osel.size === d.items.length) d.osel.clear(); else d.items.forEach((x) => d.osel.add(x.uid)); renderOrganizer(); };
function rotateSel(by) {
  const d = D(); const sel = selectedItems(d); if (!sel.length) { toast("Select pages."); return; }
  commit();
  for (const it of sel) {
    const [W, H] = itemDims(it);
    // keep edits on the rotated page where they were on the content
    for (const o of d.objects[it.uid] || []) rotObj(o, W, H, by);
    it.rot = (it.rot + by + 360) % 360;
  }
  renderOrganizer();
}
function rotObj(o, W, H, by) {     // clockwise steps of 90; W x H = page size before the turn
  const steps = ((by + 360) % 360) / 90;
  for (let n = 0; n < steps; n++) {
    const cH = n % 2 ? W : H;
    if (o.type === "shape" && (o.kind === "line" || o.kind === "arrow")) {
      const p1 = [cH - o.y, o.x], p2 = [cH - (o.y + o.h), o.x + o.w];
      o.x = p1[0]; o.y = p1[1]; o.w = p2[0] - p1[0]; o.h = p2[1] - p1[1];
    } else if (o.type === "text" || o.type === "fix") {
      const cx = o.x + o.w / 2, cy = o.y + o.h / 2; const nx = cH - cy, ny = cx;
      o.x = nx - o.w / 2; o.y = ny - o.h / 2;
    } else if (o.type === "image") {   // turns with the page around its center (swapping w/h squashed it)
      const cx = o.x + o.w / 2, cy = o.y + o.h / 2; const nx = cH - cy, ny = cx;
      o.x = nx - o.w / 2; o.y = ny - o.h / 2; o.angle = ((o.angle || 0) + 90) % 360;
    } else { [o.x, o.y, o.w, o.h] = [cH - (o.y + o.h), o.x, o.h, o.w]; }
    if (o.orig) { const r = o.orig; o.orig = [cH - r[3], r[0], cH - r[1], r[2]]; }
  }
}
$("#oRotL").onclick = () => rotateSel(-90);
$("#oRotR").onclick = () => rotateSel(90);
$("#oDel").onclick = async () => {
  const d = D(); const sel = selectedItems(d); if (!sel.length) { toast("Select pages."); return; }
  if (sel.length === d.items.length) { await vd.message("Can't delete all pages."); return; }
  commit();
  dropPages(d, sel.map((x) => x.uid)); d.osel.clear();
  renderOrganizer();
  undoToast(sel.length === 1 ? "Page deleted." : `${formatNumber(sel.length)} pages deleted.`);
};
$("#oAdd").onclick = async () => {
  const r = await safe(() => api("/api/pick-open", { body: {} })); if (!r || !r.docs.length) return;
  appendDocs(r.docs);
};
function appendDocs(infos) {
  const d = D(); commit();
  for (const info of infos) { d.srcInfo[info.id] = info; d.items.push(...itemsFromInfo(info)); }
  renderOrganizer();
  autoOcr();
  requestAnimationFrame(() => ($("#ogrid").scrollTop = $("#ogrid").scrollHeight));
}
function realObjects(objects) {      // without boxes picked or added and left unchanged (_fresh)
  const r = {};
  for (const [u, list] of Object.entries(objects)) r[u] = list.filter((o) => !o._fresh);
  return r;
}
function payload(d, items = d.items) {
  return { items: items.map((i) => ({ src: i.src, page: i.page, rot: i.rot, uid: i.uid })), objects: realObjects(d.objects), forms: d.forms, name: d.name };
}
$("#oExtract").onclick = async () => {
  const d = D(); const sel = selectedItems(d); if (!sel.length) { toast("Select pages."); return; }
  const stem = d.name.replace(/\.pdf$/i, "");
  const r = await safe(() => api("/api/extract", { body: { ...payload(d, sel), suggest: (d.path ? d.path.replace(/[^\\/]+$/, "") : "") + `${stem}_izdvojeno.pdf` } }));
  if (r && r.path) savedToast(r.path);
};
$("#oSplit").onclick = async () => {
  const d = D();
  if (!d.osel.size) { await vd.message("Select the pages where each new part starts."); return; }
  const parts = []; let cur = [];
  d.items.forEach((it, i) => { if (i > 0 && d.osel.has(it.uid) && cur.length) { parts.push(cur); cur = []; } cur.push(it); });
  if (cur.length) parts.push(cur);
  if (parts.length < 2) { await vd.message("Select at least one page after the first."); return; }
  if (!(await vd.confirm(`Split into ${parts.length} files?`, { ok: "Split" }))) return;
  const r = await safe(() => api("/api/split", { body: { parts: parts.map((p) => payload(d, p).items), objects: d.objects, forms: d.forms, name: d.name,
    dir: d.path ? d.path.replace(/[\\/][^\\/]+$/, "") : "" } }));
  if (r && r.paths) savedToast(r.paths[0], `Saved ${r.paths.length} files.`);
};

// ---------- save / print ----------
function savedToast(path, text = "Saved.") {
  const t = document.createElement("div");
  t.innerHTML = `${OK_ICON}<span></span><button class="ghost">${icon("folder")}Show</button>`;
  $("span", t).textContent = text;
  $("button", t).onclick = () => api("/api/show-in-folder", { body: { path } });
  showToast(t, 5000);
}
async function save(ask = false) {
  const d = D(); if (!d) return;
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  if (d.items.some((i) => d.srcInfo[i.src] && d.srcInfo[i.src].signed) &&
      !(await vd.confirm(`“${d.name}” is digitally signed. Saving makes the signature invalid.`, { ok: "Save anyway" }))) return;
  const send = (ask) => safe(() => api("/api/save", { body: { ...payload(d), path: d.path, ask, name: d.name } }));
  let r = await send(ask || !d.path);
  if (r && r.missing) {
    if (!(await vd.confirm(`“${d.name}” was renamed, moved or deleted.`, { ok: "Save as…" }))) return;
    r = await send(true);
  }
  if (!r || r.cancelled) return;
  const info = r.doc;
  d.name = info.name; d.path = info.path; d.items = itemsFromInfo(info); d.objects = {}; d.forms = {};
  d.srcInfo = { [info.id]: info }; d.dirty = false; d.base = false; d.hist = []; d.fut = []; d.osel.clear(); S.sel = null;
  formCache.clear();
  renderAll(); persist();
  savedToast(r.path);
}
async function printDlg() {
  const d = D(); if (!d) return;
  const pr = await safe(() => api("/api/printers")); if (!pr) return;
  if (!pr.available) { await vd.message("Printing works only on Windows."); return; }
  if (!pr.printers.length) { await vd.message("No printer found."); return; }
  const o = { printer: pr.default || pr.printers[0], pages: "", copies: 1, gray: false, duplex: false, fit: true, perSheet: 1 };
  const drv = new Set(pr.driver || []);
  const it = d.items[d.curPage || 0];
  const res = await modal("Print", (body) => {
    body.innerHTML = `<div class="pr"><div class="pr-prev"><img alt="" src="${pageImgUrl(it, 300)}"></div><div class="pr-opts"></div></div>`;
    const P = $(".pr-opts", body);
    const pb = document.createElement("button"); pb.className = "sel-btn";
    const showP = () => (pb.innerHTML = `<span>${esc(o.printer)}</span>${icon("down")}`); showP();
    pb.onclick = () => openMenu(pb, pr.printers.map((n) => ({ label: n, on: n === o.printer, fn: () => { o.printer = n; showP(); showD(); } })));
    // the driver's own window: presets (sublimation paper, colour profile) exist only there
    const db = document.createElement("button"); db.className = "sel-btn drv-btn";
    const showD = () => {
      const on = drv.has(o.printer);
      db.innerHTML = `<span>Printer settings${on ? " (custom)" : ""}</span>${icon("settings")}`;
      cs.style.display = ds.style.display = on ? "none" : "";      // colour and sides come from the driver then
    };
    db.onclick = async () => {
      const r = await api("/api/print/properties", { body: { printer: o.printer } }).catch(() => null);
      if (r && r.ok) { drv.add(o.printer); showD(); }
    };
    const pr2 = row(2); pr2.append(pb, db); P.appendChild(pr2);
    const r = row(2);
    const f1 = document.createElement("label"); f1.className = "field"; f1.innerHTML = "Pages<input placeholder=\"all\">";
    $("input", f1).oninput = (e) => (o.pages = e.target.value);
    const f2 = document.createElement("label"); f2.className = "field"; f2.innerHTML = "Copies<input value=\"1\">";
    $("input", f2).oninput = (e) => (o.copies = Math.max(1, parseInt(e.target.value) || 1));
    r.append(f1, f2); P.appendChild(r);
    const cs = seg([["Color", false], ["Black & white", true]], o.gray, (v) => (o.gray = v)); P.appendChild(cs);
    const ds = seg([["One-sided", false], ["Two-sided", true]], o.duplex, (v) => (o.duplex = v)); P.appendChild(ds);
    showD();
    P.appendChild(seg([["Fit", true], ["Actual size", false]], o.fit, (v) => (o.fit = v)));
    P.appendChild(seg([["1 per sheet", 1], ["2 per sheet", 2]], o.perSheet, (v) => (o.perSheet = v)));
  }, [{ label: "Cancel", value: false }, { label: "Print", value: true, cls: "primary" }]);
  if (!res) return;
  if (o.pages.trim().toLowerCase() === "ova") o.pages = String((d.curPage || 0) + 1);
  o.driver = drv.has(o.printer);
  const r = await safe(() => api("/api/print", { body: { ...payload(d), options: o } })); if (!r) return;
  const prog = showProgress("Printing…");
  for (;;) {
    await new Promise((x) => setTimeout(x, 600));
    const st = await api("/api/print/" + r.job).catch(() => ({ state: "greška", error: "PDFactory is not responding." }));
    prog.set(st.total ? st.done / st.total : 0);
    if (st.state !== "radi") { prog.close(); if (st.state === "greška") await vd.message(st.error || "Printing failed."); else toast("Sent to printer."); return; }
  }
}
function seg(opts, cur, cb) {
  const s = document.createElement("div"); s.className = "seg"; s.style.setProperty("--n", opts.length);
  for (const [label, v] of opts) {
    const b = document.createElement("button"); b.textContent = label; b.className = v === cur ? "on" : "";
    b.onclick = () => { $$("button", s).forEach((x) => x.classList.remove("on")); b.classList.add("on"); cb(v); };
    s.appendChild(b);
  }
  return s;
}
// app modal with own content (same look as dialog.js; Esc / click outside = cancel)
function modal(title, build, buttons) {
  return new Promise((resolve) => {
    const ov = document.createElement("div"); ov.className = "vd-overlay";
    ov.innerHTML = `<div class="vd-card dlg" role="dialog" aria-modal="true"><h2></h2><div class="body"></div><div class="vd-buttons"></div></div>`;
    $("h2", ov).textContent = title;
    const close = (v) => { removeEventListener("keydown", key, true); ov.remove(); closeMenu(); resolve(v); };
    const key = (e) => { if (e.key === "Escape" && !openMenu.el) { e.preventDefault(); close(false); } };
    for (const b of buttons) {
      const el = document.createElement("button"); el.textContent = b.label; if (b.cls) el.className = b.cls;
      el.onclick = () => close(b.value); $(".vd-buttons", ov).appendChild(el);
    }
    if (!buttons.length) {                  // no buttons below (Settings): X in the top right corner, as in Košnica
      $(".vd-buttons", ov).remove();
      const head = document.createElement("div"); head.className = "dlg-head";
      const h2 = $("h2", ov); h2.replaceWith(head); head.appendChild(h2);
      const x = document.createElement("button"); x.className = "sq ghost"; x.setAttribute("aria-label", "Close");
      x.dataset.tip = "Close (Esc)"; x.innerHTML = icon("x"); x.onclick = () => close(false); head.appendChild(x);
    }
    ov.addEventListener("mousedown", (e) => { if (e.target === ov) close(false); });
    addEventListener("keydown", key, true);
    const bd = $(".body", ov);
    bd.addEventListener("scroll", () => { if (bd.scrollLeft) bd.scrollLeft = 0; });   // content never shifts sideways
    build(bd, close);
    document.body.appendChild(ov);
  });
}

// ---------- settings ----------
async function settingsDlg() {
  let s = await safe(() => api("/api/settings")); if (!s) return;
  await modal("Settings", (body) => {
    body.closest(".dlg").classList.add("dlg-set");
    let host = null;
    const draw = () => {
      const was = host && $(".vsn-nav button.on", host);          // stay in the same area after a change
      const area = was ? was.textContent : null;
      const h = document.createElement("div");
      const sec = (t) => { const x = document.createElement("div"); x.className = "set-sec"; x.dataset.sn = t; h.appendChild(x); return x; };
      // UI12: name left, control right; the description goes in a new line under the name
      const srow = (parent, label, el, desc) => {
        const r = document.createElement("div"); r.className = "set-row";
        r.innerHTML = `<div class="set-lbl"><span>${label}</span>${desc ? `<small class="muted">${desc}</small>` : ""}</div>`;
        if (el) r.appendChild(el);
        parent.appendChild(r); return r;
      };
      const tgl = (on, fn) => { const b = document.createElement("button"); b.className = "tgl" + (on ? " on" : ""); b.dataset.notip = ""; b.setAttribute("aria-label", "Toggle");
        b.onclick = () => { b.classList.toggle("on"); setTimeout(fn, 240); }; return b; };   // UI33: let the knob land before the redraw

      // ---- General
      const g = sec("General");
      srow(g, "Theme", seg([["Dark", "dark"], ["Light", "light"]], s.theme, async (v) => {
        document.documentElement.dataset.theme = v; s = await api("/api/settings", { body: { theme: v } }); }));
      if (s.windows) {
        srow(g, "Start with Windows", tgl(s.autostart, async () => { s = await api("/api/settings", { body: { autostart: !s.autostart } }); draw(); }),
          "PDFactory waits next to the clock, so PDFs open at once");
        srow(g, "Keep in tray when closed", tgl(s.close_to_tray, async () => { s = await api("/api/settings", { body: { close_to_tray: !s.close_to_tray } }); draw(); }),
          "X hides the window instead of quitting");
        if (s.is_default) {
          bar("def", null);                              // "no longer the default" is not true anymore
          const ok = document.createElement("span"); ok.className = "ok isdef";
          ok.innerHTML = `${icon("check")}Default app`;
          srow(g, "PDF app", ok);
        } else {
          srow(g, "PDF app", btn("Set as default", async () => { await api("/api/default-app", { body: {} }); watchDefault(); }),
            "Double click on a PDF opens it in PDFactory");
        }
      }

      // ---- Log: crash reports on top, then the list right here, no extra click (UI12)
      const lg = sec("Log");
      srow(lg, "Send crash reports", tgl(s.crash_reports, async () => { s = await api("/api/settings", { body: { crash_reports: !s.crash_reports } }); draw(); }),
        "No file names or personal data");
      const ctl = document.createElement("div"); ctl.className = "log-ctl";
      const q = document.createElement("input"); q.placeholder = "Search";
      let only = false, days = 3;
      const list = document.createElement("div"); list.className = "log";
      const load = async () => {
        const r = await api(`/api/log?days=${days}&problems=${only}&q=${encodeURIComponent(q.value)}`).catch(() => ({ lines: [] }));
        list.innerHTML = r.lines.map((l) => `<div class="${/ (ERROR|CRITICAL|WARNING) /.test(l) || /^\s|Traceback/.test(l) ? "e" : ""}">${esc(l)}</div>`).join("") || '<span class="muted">Empty</span>';
        list.scrollTop = list.scrollHeight;
      };
      q.oninput = () => { clearTimeout(q.t); q.t = setTimeout(load, 250); };
      const per = seg([["Today", 1], ["3 days", 3], ["7 days", 7], ["30 days", 30]], days, (v) => { days = v; load(); });
      const pb = btn("Problems only", () => { only = !only; pb.classList.toggle("on", only); load(); });
      ctl.append(q, pb);
      lg.append(ctl, per, list);
      const lr = srow(lg, `Size: ${formatNumber(s.log_mb, 1)} MB`, null);
      const lb = document.createElement("div"); lb.className = "row-btns";
      if (s.windows) lb.append(btn(icon("folder") + "Open folder", () => api("/api/log/open", { body: {} }).catch(() => {})));
      const ld = btn("Hold to delete older than 30 days", null, "danger-btn");      // UI33: irreversible, so hold ~1 s instead of a confirm
      vhold(ld, async () => { await api("/api/log/delete", { body: { days: 30 } }); s = await api("/api/settings"); draw(); toast("Log entries older than 30 days deleted."); });
      lb.append(ld);
      lr.appendChild(lb);
      load();

      // ---- Version (V3)
      const v = sec("Version");
      const vr = document.createElement("div"); vr.className = "set-row";
      const info = document.createElement("div"); info.className = "ver";
      info.innerHTML = `<span>${esc(s.version)}</span><span class="ver-st"></span>`;
      vr.appendChild(info);
      const st = $(".ver-st", info);
      let vb = null;
      const paint = () => {                     // state of the last check, automatic or by hand
        const u = S.upd;
        const nova = !!u && u.r.ok && (u.r.behind || u.r.restart);
        if (vb) vb.innerHTML = nova ? icon("download") + "Update now" : icon("refresh") + "Check for updates";   // also while checking
        if (vb) vb.classList.toggle("primary", nova);
        if (!u) { st.innerHTML = '<span class="muted">Checking…</span>'; return; }
        st.innerHTML = !u.r.ok ? `<span class="muted">Check failed · ${formatTime(u.at)}</span>`
          : nova ? `<span class="accent">New version ${esc(u.r.version || "")}</span><span class="muted">· installs by itself when PDFactory is closed</span>`
          : `<span class="ok">${icon("check")}Up to date</span><span class="muted">· checked ${formatTime(u.at)}</span>`;
      };
      if (s.git) {
        vb = btn("", async () => {
          let r = S.upd && S.upd.r;
          if (!(r && r.ok && (r.behind || r.restart))) { st.innerHTML = '<span class="muted">Checking…</span>'; r = await checkUpd(); paint(); }
          if (r.ok && (r.behind || r.restart)) {   // one click: check, download and restart
            vb.disabled = true; st.innerHTML = `<span class="ok">Updating to ${esc(r.version || "the new version")}…</span>`;
            if (!(await doUpdate(r))) { vb.disabled = false; paint(); }
          }
        });
        vr.appendChild(vb);
      }
      paint();
      if (s.git && (!S.upd || Date.now() - S.upd.at > 3600 * 1000)) checkUpd().then(() => h.isConnected && paint());
      v.appendChild(vr);

      // ---- About: short, then engines and licences right below (no "More")
      const ab = sec("About");
      const about = document.createElement("div"); about.className = "about";
      about.innerHTML = `
        <p>PDFactory reads and edits PDF files on this computer. A small local server (127.0.0.1) does the PDF work and this window
        shows it. Files never leave the computer; the internet is used only for updates and crash reports (no file names or personal data; can be turned off in Log).
        No account, no subscription, no AI tokens.</p>
        <p>Made by Mirko Rudić of the Ožiljak Shared Craft Workshop (Zajednička zanatska radionica „Ožiljak“), Belgrade,
        with Claude Opus 5.5 (Anthropic).</p>
        <p>Source code: <span class="sel">github.com/MirkoRudic/pdfactory</span></p>
        <div class="lic">${[["PyMuPDF / MuPDF", "PDF engine", "AGPL 3.0"], ["Tesseract OCR", "text recognition", "Apache 2.0"],
          ["FastAPI, Uvicorn", "local server", "MIT, BSD"], ["Pillow", "images", "MIT-CMU"], ["pystray", "tray icon", "LGPL 3.0"],
          ["pywin32", "printing, Windows", "PSF"], ["pywebview", "window", "BSD"], ["pythonnet", "window (.NET)", "MIT"], ["WebView2", "page engine", "Microsoft"], ["Tabler Icons", "icons", "MIT"], ["Python", "runtime", "PSF"]]
          .map(([a, b, c]) => `<span>${a}</span><span class="muted">${b}</span><span class="muted">${c}</span>`).join("")}</div>
        <p class="muted">PDFactory license: GNU AGPL 3.0 (because of PyMuPDF). Free to use and share; if it is ever sold or
        published, its source must stay open, or PyMuPDF needs a commercial license.</p>`;
      ab.appendChild(about);

      // ---- Uninstall: always last (P9)
      if (s.windows) {
        const u = sec("Uninstall");
        const un = btn(icon("trash") + "Uninstall", () => uninstall()); un.classList.add("danger-btn");
        srow(u, "Remove PDFactory from this computer", un, "Your PDF files stay");
      }

      if (host) host.replaceWith(h); else body.appendChild(h);
      host = h;
      vsn.layout(h);
      if (area) vsn.show(h, area);
    };
    // after "Set as default": Windows Settings is a separate window; watch until PDFactory is the default (or the dialog closes)
    const watchDefault = () => {
      clearInterval(S.defWatch);
      const t0 = Date.now();
      S.defWatch = setInterval(async () => {
        if (!body.isConnected || Date.now() - t0 > 300000) { clearInterval(S.defWatch); return; }
        const r = await api("/api/default-check").catch(() => null);
        if (r && r.is_default) { clearInterval(S.defWatch); s = await api("/api/settings"); draw(); bar("def", null); }
      }, 1500);
    };
    draw();
  }, []);
  clearInterval(S.defWatch);
}

// ---------- bars: update, default program ----------
function bar(id, html, cls = "") {
  let b = document.getElementById(id);
  if (!html) { if (b) b.remove(); return null; }
  if (!b) { b = document.createElement("div"); b.id = id; $("#bars").appendChild(b); }
  b.className = "bar " + cls; b.innerHTML = html; return b;
}
// every check (at start, hourly, by hand) is remembered: Settings shows whether the app is up to date (V3)
async function checkUpd() {
  const r = await api("/api/update").catch(() => ({ ok: false }));
  S.upd = { r, at: new Date() };
  return r;
}
async function doUpdate(r) {
  if (S.docs.some((d) => d.dirty) && !(await vd.confirm("There are unsaved changes. Update now?", { ok: "Update" }))) return false;
  persist();                                   // open files and edits come back after the restart
  try { localStorage.setItem("pdfactory.upd", r.version || ""); } catch (e) { /* no storage */ }
  bar("upd", `${icon("refresh")}<span>Updating to ${esc(r.version || "the new version")}…</span>`);
  const p = await safe(() => api("/api/update", { body: {} }));
  if (p && p.ok) {
    if (p.installer) bar("upd", `${icon("refresh")}<span>Installing ${esc(r.version || "the update")}… PDFactory restarts by itself in a minute.</span>`);
    setTimeout(waitRestart, 1500); return true;
  }
  bar("upd", null);
  return false;
}
async function waitRestart() {
  for (let i = 0; i < 240; i++) {               // the installer of an installed copy takes up to a few minutes
    await new Promise((r) => setTimeout(r, 1000));
    try { const h = await (await fetch("/health")).json(); if (h.pid !== S.pid) { location.reload(); return; } } catch (e) { /* restarting */ }
  }
  bar("upd", `${icon("alert")}<span>The update did not finish. Start PDFactory again.</span>`, "red");
}
async function checkDefault() {
  const r = await api("/api/default-check").catch(() => null);
  if (r && r.ask) {                              // chosen in the installer: Windows lets only the user confirm it
    await api("/api/default-ask-done", { body: {} }).catch(() => {});
    const go = await modal("Default PDF app", (body) => {
      body.innerHTML = `<p class="dlg-msg">Windows asks you to confirm this yourself.<br>In the window that opens, choose <b>PDFactory</b> and tick <b>Always use this app</b>.</p>`;
    }, [{ label: "Not now", value: false }, { label: "Choose", value: true, cls: "primary" }]);
    if (go) await api("/api/default-app", { body: {} }).catch(() => {});
    return;
  }
  if (r && r.lost) {
    const b = bar("def", `${icon("alert")}<span>PDFactory is no longer the default PDF app.</span><button>Restore</button><button class="sq ghost" aria-label="Close">${icon("x")}</button>`, "red");
    $$("button", b)[0].onclick = async () => {        // the bar goes away once Windows reports PDFactory as default
      await api("/api/default-app", { body: {} });
      clearInterval(S.barWatch);
      const t0 = Date.now();
      S.barWatch = setInterval(async () => {
        if (!b.isConnected || Date.now() - t0 > 300000) { clearInterval(S.barWatch); return; }
        const c = await api("/api/default-check").catch(() => null);
        if (c && c.is_default) { clearInterval(S.barWatch); bar("def", null); }
      }, 1500);
    };
    $$("button", b)[1].onclick = () => b.remove();
  }
}

// ---------- log (behind a button in Settings) ----------
// ---------- uninstall ----------
async function uninstall() {
  const s = await api("/api/settings").catch(() => ({}));
  const what = s.installed ? "PDFactory and its settings will be removed. Your PDF files stay." :
    "Shortcuts, start with Windows and the PDF association will be removed. The program folder stays.";
  if (!(await vd.confirm(`Uninstall PDFactory?\n${what}`, { ok: "Uninstall", danger: true }))) return;
  S.docs = []; persist();
  await api("/api/uninstall", { body: {} }).catch(() => {});
  window.close();
}

// ---------- quit ----------
async function quit(fromClose = false) {
  const dirty = S.docs.filter((d) => d.dirty);
  if (dirty.length) {
    const names = dirty.map((d) => `“${d.name}”`).join(", ");
    const v = await modal("Quit PDFactory", (body) => {
      body.innerHTML = `<p class="dlg-msg"></p>`; $("p", body).textContent = `Save changes to ${names}?`;
    }, [{ label: "Cancel", value: false }, { label: "Don't save", value: "discard" }, { label: "Save", value: "save", cls: "primary" }]);
    if (!v) return;
    if (v === "save") {
      for (const d of dirty) {
        if (S.cur !== d.key) switchDoc(d.key);
        await save(false);
        if (d.dirty) return;                       // Save as… cancelled: PDFactory stays open
      }
    }
  } else if (!fromClose && !(await vd.confirm("Quit PDFactory?", { ok: "Quit" }))) return;
  S.docs = []; persist();                          // quitting ends the files: nothing comes back on the next start
  await api("/api/shutdown", { body: {} }).catch(() => {});
  window.close();
}

// ---------- wiring ----------
// one dialog at a time: a double click or a shortcut while a dialog is loading or open must not open a second one (two prints)
let dlgBusy = false;
async function oneDialog(fn) {
  if (dlgBusy || document.querySelector(".vd-overlay")) return;
  dlgBusy = true;
  try { await fn(); } finally { dlgBusy = false; }
}
$$(".mode").forEach((b) => (b.onclick = () => setMode(b.dataset.mode)));
$("#bOpen").onclick = $("#bOpen2").onclick = () => oneDialog(pickOpen);
$("#bSave").onclick = () => oneDialog(() => save(false));   // Save as opens a Windows window: one at a time, one write
$("#bSaveMenu").onclick = () => {
  const d = D(); if (!d) return;
  const items = [{ label: "Save as…", html: icon("save") + "Save as…", fn: () => oneDialog(() => save(true)) }];
  if (d.path) items.push({ label: "Show in folder", html: icon("folder") + "Show in folder", fn: () => api("/api/show-in-folder", { body: { path: d.path } }) });
  openMenu($("#bSaveMenu"), items, { width: 220 });
};
$("#bPrint").onclick = () => oneDialog(printDlg);
$("#bUndo").onclick = () => undo(); $("#bRedo").onclick = () => undo(true);
$("#bSettings").onclick = () => oneDialog(settingsDlg);
$("#bQuit").onclick = () => quit();   // not `quit`: the click event would arrive as fromClose and skip the question
$("#zIn").onclick = () => setZoom(S.zoom * 1.15);
$("#zFit").onclick = () => setZoom(1, "page");
$("#z100").onclick = () => setZoom(1);
$("#zOut").onclick = () => setZoom(S.zoom / 1.15);
// slider: 25%..400% on a log scale, so 100% sits in the middle and every step feels the same
function zoomToSlider(z) { return Math.round(Math.log(z / 0.25) / Math.log(16) * 1000); }
$("#zSlide").addEventListener("input", (e) => setZoom(0.25 * Math.pow(16, e.target.value / 1000)));
$("#zVal").onclick = () => openMenu($("#zVal"), [
  { label: "Auto", on: S.fit === "auto", fn: () => setZoom(1, "auto") },
  { label: "Fit width", on: S.fit === "width", fn: () => setZoom(1, "width") },
  { label: "Fit page", on: S.fit === "page", fn: () => setZoom(1, "page") },
  ...[0.5, 0.75, 1, 1.25, 1.5, 2, 3].map((z) => ({ label: formatPercent(z), on: !S.fit && Math.abs(S.zoom - z) < 0.01, fn: () => setZoom(z) })),
], { width: 150 });
$("#pages").addEventListener("scroll", () => requestAnimationFrame(trackPage), { passive: true });
$("#pages").addEventListener("wheel", (e) => { if (e.ctrlKey) { e.preventDefault(); setZoom(S.zoom * (e.deltaY < 0 ? 1.1 : 1 / 1.1)); } }, { passive: false });
$("#q").addEventListener("focus", () => { if (D() && S.mode === "pages") setMode("read"); });   // search shows hits on the pages
$("#q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { if (S.hits.length && $("#q").value.trim() === S.lastQ) gotoHit(S.hit + (e.shiftKey ? -1 : 1)); else { S.lastQ = $("#q").value.trim(); doSearch(); } }
  if (e.key === "Escape") { $("#q").value = ""; S.lastQ = ""; doSearch(); }
});
$("#qPrev").onclick = () => gotoHit(S.hit - 1);
$("#qNext").onclick = () => gotoHit(S.hit + 1);
addEventListener("resize", () => { if (S.fit && D() && S.mode !== "pages") { clearTimeout(S.rt); S.rt = setTimeout(() => setZoom(1, S.fit), 150); } });

addEventListener("keydown", (e) => {
  const inTx = e.target.closest && e.target.closest(".tx");
  const typing = inTx || /INPUT|TEXTAREA/.test(e.target.tagName);
  const k = e.key.toLowerCase(), ctrl = e.ctrlKey || e.metaKey;
  const d = D();
  if (ctrl && ["s", "o", "p"].includes(k) && (dlgBusy || document.querySelector(".vd-overlay"))) { e.preventDefault(); return; }   // not a second dialog
  if (ctrl && k === "s") { e.preventDefault(); oneDialog(() => save(e.shiftKey)); return; }
  if (ctrl && k === "o") { e.preventDefault(); oneDialog(pickOpen); return; }
  if (ctrl && k === "p") { e.preventDefault(); oneDialog(printDlg); return; }
  if (ctrl && k === "f") { e.preventDefault(); if (S.mode === "pages") setMode("read"); $("#q").focus(); $("#q").select(); return; }
  if (ctrl && k === "w") { e.preventDefault(); if (d) closeDoc(d.key); return; }
  // zoom (never the browser's own page zoom, it would scale the whole app)
  if (ctrl && k === "0") { e.preventDefault(); setZoom(1); return; }
  if (ctrl && (k === "=" || k === "+")) { e.preventDefault(); if (S.mode !== "pages") setZoom(S.zoom * 1.15); return; }
  if (ctrl && (k === "-" || k === "_")) { e.preventDefault(); if (S.mode !== "pages") setZoom(S.zoom / 1.15); return; }
  if (e.key === "F3") { e.preventDefault(); gotoHit(S.hit + (e.shiftKey ? -1 : 1)); return; }
  if (document.querySelector(".vd-overlay")) return;
  if (openMenu.el) { if (e.key === "Escape") closeMenu(); return; }
  if (typing) {
    if (e.key === "Escape") { e.target.blur(); if (inTx) select(null); }   // Esc ends typing and lets go of the box
    return;
  }
  if (ctrl && k === "z") { e.preventDefault(); undo(e.shiftKey); return; }
  if (ctrl && k === "y") { e.preventDefault(); undo(true); return; }
  if (!d) return;
  if (S.mode === "pages") {
    if (ctrl && k === "a") { e.preventDefault(); d.items.forEach((x) => d.osel.add(x.uid)); renderOrganizer(); return; }
    if (e.key === "Escape") { d.osel.clear(); renderOrganizer(); return; }
    if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); $("#oDel").click(); return; }
    return;
  }
  if (S.mode === "edit") {
    const o = selObj();
    if (o && (e.key === "Delete" || e.key === "Backspace")) { e.preventDefault(); delObj(); return; }
    if (o && e.key === "Enter" && (o.type === "text" || o.type === "fix")) { e.preventDefault(); focusText(o); return; }
    if (o && ctrl && k === "d") { e.preventDefault(); dupObj(); return; }
    if (o && ctrl && (k === "c" || k === "x")) {
      e.preventDefault(); S.clip = JSON.parse(JSON.stringify(o)); if (k === "x") delObj(); return;
    }
    if (ctrl && k === "v" && S.clip) {
      e.preventDefault();
      const c = JSON.parse(JSON.stringify(S.clip)); c.id = newUid();
      if (c.type === "fix") { c.type = "text"; delete c.orig; }
      const it = d.items[d.curPage || 0];
      if (o && objUid(o) === it.uid) { c.x = o.x + 12; c.y = o.y + 12; }
      addObj(it.uid, c); S.clip = JSON.parse(JSON.stringify(c)); return;
    }
    if (o && e.key.startsWith("Arrow")) {
      e.preventDefault(); if (!e.repeat) commit();
      const st = e.shiftKey ? 10 : 1;
      if (e.key === "ArrowLeft") o.x -= st; if (e.key === "ArrowRight") o.x += st; if (e.key === "ArrowUp") o.y -= st; if (e.key === "ArrowDown") o.y += st;
      refreshObj(o); persist(); return;
    }
    if (e.key === "Escape") { if (S.sel) select(null); else setTool("select"); return; }
  }
  // moving through the document without clicking into it first
  const page = d.curPage || 0;
  if (e.key === "PageDown" || (e.key === "ArrowRight" && !e.shiftKey)) { e.preventDefault(); scrollToPage(Math.min(d.items.length - 1, page + 1)); return; }
  if (e.key === "PageUp" || (e.key === "ArrowLeft" && !e.shiftKey)) { e.preventDefault(); scrollToPage(Math.max(0, page - 1)); return; }
  if (e.key === "Home") { e.preventDefault(); scrollToPage(0); return; }
  if (e.key === "End") { e.preventDefault(); scrollToPage(d.items.length - 1); return; }
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); $("#pages").scrollTop += (e.key === "ArrowDown" ? 60 : -60); return; }
  if (e.key === "Escape" && S.hits.length) { $("#q").value = ""; S.lastQ = ""; doSearch(); }
});

// drag & drop files onto the window
let dragDepth = 0;
addEventListener("dragenter", (e) => { if (e.dataTransfer.types.includes("Files")) { dragDepth++; document.body.classList.add("dragging"); } });
addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; document.body.classList.remove("dragging"); } });
addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("Files")) e.preventDefault(); });
addEventListener("drop", async (e) => {
  if (!e.dataTransfer.files.length) return;
  e.preventDefault(); dragDepth = 0; document.body.classList.remove("dragging");
  const files = [...e.dataTransfer.files];
  if (S.mode === "pages" && D()) {
    const infos = [];
    for (const f of files) { const fd = new FormData(); fd.append("file", f); const i = await safe(() => api("/api/upload", { form: fd })); if (i) infos.push(i); }
    if (infos.length) appendDocs(infos);
  } else uploadFiles(files);
});

// files opened from outside (double click on a PDF while PDFactory runs)
async function pollInbox() {
  try {
    const r = await api("/api/inbox" + (S.docs.some((d) => d.dirty) ? "?dirty=1" : ""));
    // the server was restarted without this window asking (update from elsewhere, --restart): its
    // document ids are gone, so reload and restore the work from storage
    r.docs.forEach(addDoc);
    if (r.pid && S.pid && r.pid !== S.pid) { persist(); location.reload(); return; }
    if (r.errors.length) vd.message(r.errors.join("\n"));
    if (r.askQuit) quit(r.askQuit === "close");
    if (r.lostDefault && !$("#def")) checkDefault();          // another program took .pdf while the window is open
  } catch (e) { /* server restarting */ }
  setTimeout(pollInbox, 1200);
}

(async function init() {
  const h = await api("/health").catch(() => ({}));
  S.pid = h.pid;
  const f = await api("/api/fonts").catch(() => ({ fonts: [], default: "Arial" }));
  S.fonts = f.fonts; S.defFont = f.default || "Arial";
  if (!S.fonts.length) setTimeout(async () => { const g = await api("/api/fonts").catch(() => null); if (g) { S.fonts = g.fonts; S.defFont = g.default; } }, 4000);
  vpill($(".modes"));        // UI33: the highlight slides between Read / Edit / Pages
  await restore();
  autoOcr();
  try {
    const v = localStorage.getItem("pdfactory.upd");
    if (v !== null) { localStorage.removeItem("pdfactory.upd"); toast(`Updated: ${h.version}`); }
  } catch (e) { /* no storage */ }
  const ext = new URLSearchParams(location.search).get("otvori");
  if (ext) history.replaceState(null, "", "/");
  renderAll();
  pollInbox();
  checkDefault();
  // V5: updates install by themselves in the background (no bar, no click); Settings shows the state
  checkUpd(); setInterval(checkUpd, 3600 * 1000);
})();
