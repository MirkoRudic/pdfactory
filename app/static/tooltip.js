// VAJB tooltip.js 1.1 - short hint when the pointer rests on a button (RULES_UI.md UI31, UI36). From PDFactory 0.6.25.
// 1.1: once a hint was shown, the next one (within 800 ms) appears at once and without fade; background --raised (UI37).
// Adobe style: a few words, the shortcut in brackets: "Print (Ctrl+P)". No setup: include the file.
//   <button data-tip="Print (Ctrl+P)">…</button>       explicit hint (wins)
//   <button aria-label="Zoom in">…</button>             icon buttons: the aria-label is the hint
// data-notip: never (e.g. a toggle whose row already names it). A button with visible text and no data-tip gets no hint (the text already says it). Hint after 500 ms,
// gone on click, key, scroll or when the pointer leaves. Styles are inside (theme variables of base.css).
(function () {
  const css = `.vtip{position:fixed;z-index:3000;pointer-events:none;max-width:280px;padding:4px 8px;border-radius:6px;
    font:12px/1.35 system-ui,sans-serif;color:var(--text,#eee);background:var(--raised,#2a2b30);
    border:1px solid var(--border,#3a3b40);box-shadow:0 4px 14px rgba(0,0,0,.35);opacity:0;transition:opacity .12s}
    .vtip.on{opacity:1}.vtip.warm{transition:none}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  let tip = null, timer = 0, cur = null, lastHide = 0;
  const text = (el) => ("notip" in el.dataset) ? "" : el.dataset.tip || (!el.textContent.trim() && el.getAttribute("aria-label")) || "";
  function hide() { clearTimeout(timer); cur = null; if (tip) { tip.remove(); tip = null; lastHide = Date.now(); } }
  function show(el) {
    const t = text(el); if (!t || !el.isConnected) return;
    const warm = Date.now() - lastHide < 800;
    tip = document.createElement("div"); tip.className = warm ? "vtip warm on" : "vtip"; tip.textContent = t; document.body.appendChild(tip);
    const r = el.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    let x = Math.round(r.left + r.width / 2 - w / 2), y = Math.round(r.bottom + 6);
    if (y + h > innerHeight - 4) y = Math.round(r.top - h - 6);           // no room below: above
    x = Math.max(4, Math.min(innerWidth - w - 4, x));
    tip.style.left = x + "px"; tip.style.top = y + "px";
    requestAnimationFrame(() => tip && tip.classList.add("on"));
  }
  document.addEventListener("mouseover", (e) => {
    const el = e.target.closest && e.target.closest("button, [data-tip], input[type=range]");
    if (el === cur) return;
    hide();
    if (!el || !text(el)) return;
    cur = el; timer = setTimeout(() => show(el), Date.now() - lastHide < 800 ? 0 : 500);
  });
  document.addEventListener("mouseout", (e) => { if (cur && !cur.contains(e.relatedTarget)) hide(); });
  for (const ev of ["mousedown", "keydown", "wheel", "blur"]) addEventListener(ev, () => { hide(); lastHide = 0; }, true);
})();
