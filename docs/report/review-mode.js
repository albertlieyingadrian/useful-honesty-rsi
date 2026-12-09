/* Review mode for review pages, like Google Docs: suggest edits in place, and comment on selected text.
 *
 * rvReview({ root, bar, key, lock })
 *   root  element whose text can be reviewed (the note's <article>)
 *   bar   element the buttons are added to (the review bar)
 *   key   localStorage key prefix; edits and comments survive a reload
 *   lock  CSS selector of parts that stay read-only (charts, controls); feedback boxes are always locked
 * Returns { edits(), comments(), markdown() } for "Copy my feedback".
 *
 * Suggest edits: deleted words show in red strikethrough and added words in green underline, live while typing.
 *   Undo and redo with Cmd/Ctrl+Z and Cmd/Ctrl+Shift+Z (or Ctrl+Y). Only leaf blocks (a paragraph, list item,
 *   table cell, heading) are editable, so each suggestion maps to one passage; an edited passage becomes plain text
 *   until it's reverted. Enter adds a line break inside the passage (shown as ↵ when added or removed).
 * Comments: select text, press "Comment", type. The text gets a yellow highlight; click it to edit or resolve.
 *   A selection is clipped to the passage it starts in.
 * Export PDF: opens the print dialog (choose "Save as PDF"). The PDF leaves out the review controls, prints in the
 *   light theme with sections expanded, and ends with a "Review notes" appendix of the edits and comments.
 */
function rvReview(opt) {
  "use strict";
  const root = opt.root, bar = opt.bar, KEY = opt.key;
  const LOCK = (opt.lock ? opt.lock + "," : "") + ".rv-box,.rv-bar,.rv-drawer,.rv-pop,.rv-banner,script,style,textarea,input,select,button";
  const SEL = "h1,h2,h3,h4,p,li,td,th,dd,dt,figcaption,blockquote,summary";

  const css = document.createElement("style");
  css.id = "rv-review-css";
  css.textContent = `
:root { --rv-del: #c2412d; --rv-ins: #2e8b6e; --rv-com: #f2c94c; --rv-accent: var(--accent, #2f5bd3); }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --rv-del: #e0705c; --rv-ins: #4fb592; --rv-com: #c9a227; } }
:root[data-theme="dark"] { --rv-del: #e0705c; --rv-ins: #4fb592; --rv-com: #c9a227; }
body.rv-editing [data-sg][contenteditable="true"] { cursor: text; }
body.rv-editing [data-sg]:hover { background: color-mix(in srgb, var(--rv-accent) 7%, transparent); }
body.rv-editing [data-sg]:focus { outline: 2px solid var(--rv-accent); outline-offset: 2px; border-radius: 3px; }
.rv-sg { border-left: 3px solid var(--rv-ins); padding-left: 6px; white-space: pre-wrap; }
ins.rv-i.rv-nl::before, del.rv-d.rv-nl::before { content: "↵"; opacity: 0.6; }
del.rv-d { color: var(--rv-del); text-decoration: line-through; text-decoration-thickness: 1.5px;
  background: color-mix(in srgb, var(--rv-del) 10%, transparent); }
ins.rv-i { color: var(--rv-ins); text-decoration: underline; text-decoration-thickness: 1.5px; text-underline-offset: 2px;
  background: color-mix(in srgb, var(--rv-ins) 12%, transparent); }
body.rv-hide-del del.rv-d { display: none; }
mark.rv-c { background: color-mix(in srgb, var(--rv-com) 45%, transparent); color: inherit; border-bottom: 2px solid var(--rv-com);
  cursor: pointer; border-radius: 2px; }
mark.rv-c.rv-on { background: color-mix(in srgb, var(--rv-com) 80%, transparent); }
.rv-banner { display: none; position: sticky; top: 0; z-index: 40; margin: 0 0 12px; padding: 8px 12px; border-radius: 8px;
  background: var(--rv-accent); color: #fff; font: 13px/1.45 -apple-system, "Segoe UI", system-ui, sans-serif; }
body.rv-editing .rv-banner { display: block; }
.rv-sgbtn { font: inherit; padding: 0.3rem 0.8rem; border-radius: 999px; border: 1px solid currentColor; background: transparent;
  color: inherit; cursor: pointer; }
.rv-sgbtn[aria-pressed="true"] { background: var(--rv-accent); border-color: var(--rv-accent); color: #fff; }
.rv-sgbtn:disabled { opacity: 0.4; cursor: default; }
.rv-pop { position: absolute; z-index: 70; width: min(320px, calc(100vw - 32px)); display: grid; gap: 8px; padding: 10px 12px;
  background: var(--canvas, var(--panel, var(--bg, #fff))); color: var(--ink, inherit);
  border: 1px solid color-mix(in srgb, currentColor 25%, transparent); border-left: 4px solid var(--rv-com); border-radius: 8px;
  box-shadow: 0 6px 24px rgb(0 0 0 / 0.2); font: 13px/1.45 -apple-system, "Segoe UI", system-ui, sans-serif; }
.rv-pop textarea { width: 100%; min-height: 70px; box-sizing: border-box; font: inherit; padding: 6px 8px; border-radius: 6px;
  border: 1px solid color-mix(in srgb, currentColor 25%, transparent); background: transparent; color: inherit; resize: vertical; }
.rv-pop .rv-q { font-style: italic; opacity: 0.75; }
.rv-pop .rv-row { display: flex; gap: 6px; justify-content: flex-end; flex-wrap: wrap; }
.rv-cbtn { position: absolute; z-index: 70; font: 600 12px/1 -apple-system, "Segoe UI", system-ui, sans-serif; padding: 7px 11px;
  border-radius: 999px; border: 0; background: var(--rv-com); color: #1f1d1a; cursor: pointer; box-shadow: 0 2px 10px rgb(0 0 0 / 0.2); }
.rv-drawer { position: fixed; left: 0; right: 0; bottom: 0; z-index: 60; max-height: 70vh; overflow: auto;
  background: var(--canvas, var(--panel, var(--bg, #fff))); color: var(--ink, inherit); border-top: 2px solid var(--rv-accent);
  box-shadow: 0 -6px 20px rgb(0 0 0 / 0.18); padding: 16px max(16px, env(safe-area-inset-right, 0px))
  calc(16px + env(safe-area-inset-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px));
  font: 14px/1.5 -apple-system, "Segoe UI", system-ui, sans-serif; }
.rv-drawer-in { max-width: 900px; margin: 0 auto; display: grid; gap: 10px; }
.rv-drawer-head { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between; }
.rv-chg { border: 1px solid color-mix(in srgb, currentColor 20%, transparent); border-radius: 8px; padding: 10px 12px; display: grid; gap: 6px; }
.rv-chg.rv-com { border-left: 4px solid var(--rv-com); }
.rv-chg-sec { font-size: 11px; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.7; }
.rv-chg-body { cursor: pointer; }
.rv-chg button { justify-self: start; }
.rv-print-notes { display: none; }
@media print {
  .rv-bar, .rv-drawer, .rv-pop, .rv-cbtn, .rv-banner, .rv-sgbtn, .theme-toggle, .topbar { display: none !important; }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body.rv-editing [data-sg]:hover, [data-sg]:focus { background: none !important; outline: none !important; }
  .rv-print-notes { display: block; break-before: page; margin-top: 24px; font-size: 12px; }
  .rv-print-notes h2 { font-size: 18px; margin: 0 0 8px; }
  .rv-print-notes h3 { font-size: 14px; margin: 14px 0 6px; }
  .rv-print-notes ol { padding-left: 1.2em; }
  .rv-print-notes li { margin-bottom: 8px; break-inside: avoid; }
  .rv-print-notes .rv-sec { font-size: 10px; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.7; }
  tr, figure, img, svg, .rv-chg { break-inside: avoid; }
  h1, h2, h3 { break-after: avoid; }
}
/* Hidden means hidden: page styles that set display on these (display: grid, inline-flex) must not override it. */
.rv-pop[hidden], .rv-cbtn[hidden], .rv-drawer[hidden], .rv-sgbtn[hidden], .rv-banner[hidden] { display: none !important; }
`;
  document.head.appendChild(css);

  // ---- register reviewable passages, each with its original text and the section it sits in
  const orig = new Map(), cur = new Map();
  let id = 0, section = "Top of page";
  root.querySelectorAll("h2,h3," + SEL).forEach((el) => {
    if (el.closest(LOCK)) return;
    if (/^H[23]$/.test(el.tagName)) section = headingText(el);
    if (el.querySelector(SEL) || !el.textContent.trim()) return;
    const k = String(++id);
    el.dataset.sg = k;
    orig.set(k, { text: el.innerText.trim(), html: el.innerHTML, section: /^H[23]$/.test(el.tagName) ? headingText(el) : section });
  });
  function headingText(h) {
    const c = h.cloneNode(true);
    c.querySelectorAll("a").forEach((a) => { if (a.textContent.trim() === "#") a.remove(); });
    return c.textContent.replace(/\s+/g, " ").replace(/^#\s*/, "").trim();
  }
  const elOf = (k) => root.querySelector('[data-sg="' + k + '"]');
  const store = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch (e) {} };
  const load = (k) => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } };

  // ---- word diff (longest common subsequence over words and spaces); changes separated only by a space are grouped
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function diff(a, b) {
    const A = a.match(/\s+|[^\s]+/g) || [], B = b.match(/\s+|[^\s]+/g) || [], n = A.length, m = B.length;
    const L = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    let i = 0, j = 0, out = "", dl = "", ad = "";
    const tag = (t, cls, x) => "<" + t + ' class="' + cls + (x.includes("\n") ? " rv-nl" : "") + '">' + esc(x) + "</" + t + ">";
    const flush = () => { if (dl) out += tag("del", "rv-d", dl); if (ad) out += tag("ins", "rv-i", ad); dl = ad = ""; };
    while (i < n && j < m) {
      if (A[i] === B[j]) {
        if ((dl || ad) && /^\s+$/.test(A[i]) && i + 1 < n && j + 1 < m && A[i + 1] !== B[j + 1]) { dl += A[i]; ad += B[j]; i++; j++; continue; }
        flush(); out += esc(A[i]); i++; j++;
      } else if (L[i + 1][j] >= L[i][j + 1]) dl += A[i++];
      else ad += B[j++];
    }
    while (i < n) dl += A[i++];
    while (j < m) ad += B[j++];
    flush();
    return out;
  }

  // ---- a passage's current text is everything outside <del>; positions are offsets in that text
  function liveNodes(el) {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement.closest("del.rv-d") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const a = []; let n;
    while ((n = w.nextNode())) a.push(n);
    return a;
  }
  const liveText = (el) => liveNodes(el).map((n) => n.nodeValue).join("");
  function offsetOf(el, node, off) {
    let acc = 0;
    for (const n of liveNodes(el)) { if (n === node) return acc + off; acc += n.nodeValue.length; }
    const pre = document.createRange(); pre.selectNodeContents(el); pre.setEnd(node, off);
    return liveNodes(el).filter((n) => pre.intersectsNode(n)).reduce((s, n) => s + n.nodeValue.length, 0);
  }
  function caretOffset(el) { const s = getSelection(); return s.rangeCount ? offsetOf(el, s.getRangeAt(0).startContainer, s.getRangeAt(0).startOffset) : null; }
  function setCaret(el, off) {
    const r = document.createRange(), s = getSelection(); let acc = 0;
    for (const n of liveNodes(el)) {
      const len = n.nodeValue.length;
      if (off != null && off <= acc + len) { r.setStart(n, off - acc); r.collapse(true); s.removeAllRanges(); s.addRange(r); return; }
      acc += len;
    }
    r.selectNodeContents(el); r.collapse(false); s.removeAllRanges(); s.addRange(r);
  }

  // ================= comments =================
  const CKEY = KEY + ":comments";
  let comments = load(CKEY) || [];  // { id, k, quote, start, text }
  const saveComments = () => { store(CKEY, comments.length ? JSON.stringify(comments) : ""); refresh(); };
  function unpaint(el) {
    el.querySelectorAll("mark.rv-c").forEach((m) => { m.replaceWith(...m.childNodes); });
    el.normalize();
  }
  // Wrap [a, b) of the passage's live text in <mark>, one piece per text node it crosses.
  function wrap(el, a, b, cid) {
    let acc = 0; const pieces = [];
    for (const n of liveNodes(el)) {
      const s = acc, e = acc + n.nodeValue.length; acc = e;
      const x = Math.max(a, s), y = Math.min(b, e);
      if (x < y) pieces.push([n, x - s, y - s]);
    }
    pieces.forEach(([n, x, y]) => {
      let t = n;
      if (x > 0) t = t.splitText(x);
      if (y - x < t.nodeValue.length) t.splitText(y - x);
      const m = document.createElement("mark"); m.className = "rv-c"; m.dataset.c = cid; m.title = "Comment: click to open";
      t.replaceWith(m); m.appendChild(t);
    });
  }
  function paint(el) {
    unpaint(el);
    const text = liveText(el);
    comments.filter((c) => c.k === el.dataset.sg).forEach((c) => {
      let at = text.indexOf(c.quote, Math.max(0, c.start - 40));
      if (at < 0) at = text.indexOf(c.quote);
      c.lost = at < 0;  // the quoted text was edited away; the comment stays in the list
      if (at >= 0) wrap(el, at, at + c.quote.length, c.id);
    });
  }

  // ---- suggestion state: draw a passage from `cur`, then repaint its comments
  let editing = false;
  function draw(el) {
    const k = el.dataset.sg, o = orig.get(k);
    if (!cur.has(k)) { el.innerHTML = o.html; el.classList.remove("rv-sg"); }
    else {
      el.innerHTML = diff(o.text, cur.get(k)); el.classList.add("rv-sg");
      el.querySelectorAll("del.rv-d").forEach((d) => (d.contentEditable = "false"));
    }
    paint(el);
  }
  function setText(k, text) { if (text == null || text === orig.get(k).text) cur.delete(k); else cur.set(k, text); }
  const EKEY = KEY;
  function saveEdits() {
    const o = {}; cur.forEach((t, k) => (o[k] = { o: orig.get(k).text, t: t }));
    store(EKEY, cur.size ? JSON.stringify(o) : "");
    refresh();
  }
  const savedEdits = load(EKEY) || {};
  Object.keys(savedEdits).forEach((k) => { if (orig.has(k) && orig.get(k).text === savedEdits[k].o) cur.set(k, savedEdits[k].t); });
  new Set([...cur.keys(), ...comments.map((c) => c.k)]).forEach((k) => { if (elOf(k)) draw(elOf(k)); });

  // ---- undo / redo for edits: typing within 800 ms in the same passage is one step
  const hist = [], fwd = []; let lastK = null, lastT = 0;
  function record(k, before, after, group) {
    const now = Date.now();
    if (group && hist.length && lastK === k && now - lastT < 800) hist[hist.length - 1].after = after;
    else hist.push({ k: k, before: before, after: after });
    lastK = group ? k : null; lastT = now; fwd.length = 0;
  }
  function jump(from, to, useBefore) {
    const e = from.pop();
    if (!e) return;
    to.push(e); lastK = null;
    setText(e.k, useBefore ? e.before : e.after);
    const el = elOf(e.k); draw(el);
    if (editing) { el.focus(); setCaret(el, null); }
    el.scrollIntoView({ block: "nearest" });
    saveEdits();
  }
  const undo = () => jump(hist, fwd, true), redo = () => jump(fwd, hist, false);

  // ---- live editing
  function onEdit(el) {
    const k = el.dataset.sg, prev = cur.has(k) ? cur.get(k) : orig.get(k).text, now = liveText(el);
    if (now === prev) return;
    const off = caretOffset(el);
    record(k, prev, now, true); setText(k, now); draw(el); setCaret(el, off); saveEdits();
  }
  let composing = false;
  root.addEventListener("compositionstart", () => (composing = true));
  root.addEventListener("compositionend", (e) => { composing = false; const el = e.target.closest("[data-sg]"); if (el && editing) onEdit(el); });
  root.addEventListener("input", (e) => { if (composing || !editing) return; const el = e.target.closest("[data-sg]"); if (el) onEdit(el); });
  // Replace the selection (or insert at the caret) with `str`, working on the passage's live text.
  function insertAtCaret(el, str) {
    const s = getSelection();
    if (!s.rangeCount) return;
    const r = s.getRangeAt(0), text = liveText(el);
    const a = offsetOf(el, r.startContainer, r.startOffset);
    const b = el.contains(r.endContainer) ? offsetOf(el, r.endContainer, r.endOffset) : text.length;
    const k = el.dataset.sg, prev = cur.has(k) ? cur.get(k) : orig.get(k).text, now = text.slice(0, a) + str + text.slice(b);
    if (now === prev) return;
    record(k, prev, now, true); setText(k, now); draw(el); setCaret(el, a + str.length); saveEdits();
  }
  root.addEventListener("keydown", (e) => {
    const el = editing && e.key === "Enter" && e.target.closest("[data-sg]");
    if (!el) return;
    e.preventDefault();
    insertAtCaret(el, "\n");  // Enter and Shift+Enter both add a line break inside the passage
  });
  root.addEventListener("paste", (e) => {
    const el = editing && e.target.closest("[data-sg]");
    if (!el) return;
    e.preventDefault();
    insertAtCaret(el, (e.clipboardData || window.clipboardData).getData("text/plain").replace(/\r\n?/g, "\n"));
  });
  document.addEventListener("keydown", (e) => {
    if (!(e.metaKey || e.ctrlKey) || e.altKey) return;
    const t = e.target, inField = t && (t.tagName === "TEXTAREA" || t.tagName === "INPUT");
    if (inField || !(editing || hist.length || fwd.length)) return; // text boxes keep the browser's own undo
    const k = e.key.toLowerCase();
    if (k === "z" && !e.shiftKey) { e.preventDefault(); undo(); }
    else if ((k === "z" && e.shiftKey) || (k === "y" && !e.metaKey)) { e.preventDefault(); redo(); }
  });

  // ================= UI =================
  const btn = (label, title) => { const b = document.createElement("button"); b.type = "button"; b.className = "rv-sgbtn"; b.textContent = label; if (title) b.title = title; return b; };
  const bEdit = btn("✎ Suggest edits", "Edit the text in place; changes show as suggestions");
  const bUndo = btn("↶", "Undo (Cmd/Ctrl+Z)"), bRedo = btn("↷", "Redo (Cmd/Ctrl+Shift+Z)");
  const bHide = btn("Hide deletions", "Show only the new text");
  const bList = btn("Edits & comments", "List every suggested edit and comment");
  const bPdf = btn("Export PDF", "Print or save as PDF, with a Review notes appendix");
  bEdit.setAttribute("aria-pressed", "false");
  [bEdit, bUndo, bRedo, bHide, bList, bPdf].forEach((b) => bar.appendChild(b));
  const banner = document.createElement("div");
  banner.className = "rv-banner"; banner.setAttribute("role", "status");
  banner.innerHTML = "<b>Suggesting.</b> Click any passage and type: deletions show in red, additions in green. " +
    "Undo with Cmd/Ctrl+Z, redo with Cmd/Ctrl+Shift+Z. Select text to comment. Everything is saved in this browser.";
  root.insertBefore(banner, root.firstChild);

  // ---- comment button on selection, and the comment popover
  const cbtn = document.createElement("button");
  cbtn.type = "button"; cbtn.className = "rv-cbtn"; cbtn.textContent = "💬 Comment"; cbtn.hidden = true;
  document.body.appendChild(cbtn);
  const pop = document.createElement("div");
  pop.className = "rv-pop"; pop.hidden = true; pop.setAttribute("role", "dialog"); pop.setAttribute("aria-label", "Comment");
  document.body.appendChild(pop);
  let pending = null;  // { k, start, end, quote } for a new comment
  const place = (node, rect) => {
    node.style.top = window.scrollY + rect.bottom + 8 + "px";
    node.style.left = Math.max(16, Math.min(window.scrollX + rect.left, window.scrollX + document.documentElement.clientWidth - node.offsetWidth - 16)) + "px";
  };
  function selectionTarget() {
    const s = getSelection();
    if (!s.rangeCount || s.isCollapsed) return null;
    const r = s.getRangeAt(0), start = r.startContainer.nodeType === 3 ? r.startContainer.parentElement : r.startContainer;
    const el = start && start.closest("[data-sg]");
    if (!el || !root.contains(el) || el.closest(LOCK)) return null;
    const a = offsetOf(el, r.startContainer, r.startOffset);
    const b = el.contains(r.endContainer) ? offsetOf(el, r.endContainer, r.endOffset) : liveText(el).length;
    const text = liveText(el), quote = text.slice(a, b);
    if (!quote.trim()) return null;
    return { k: el.dataset.sg, start: a, quote: quote, rect: r.getBoundingClientRect() };
  }
  document.addEventListener("selectionchange", () => {
    if (!pop.hidden) return;
    const t = selectionTarget();
    if (!t) { cbtn.hidden = true; return; }
    pending = t; cbtn.hidden = false; place(cbtn, t.rect);
  });
  cbtn.addEventListener("mousedown", (e) => e.preventDefault());  // keep the selection
  cbtn.addEventListener("click", () => { if (pending) openPop(null, pending); cbtn.hidden = true; });
  function openPop(c, target) {
    const isNew = !c;
    pop.innerHTML = '<div class="rv-q"></div><textarea aria-label="Comment text" placeholder="Add a comment"></textarea><div class="rv-row"></div>';
    pop.querySelector(".rv-q").textContent = "“" + (isNew ? target.quote : c.quote).slice(0, 140) + ((isNew ? target.quote : c.quote).length > 140 ? "…" : "") + "”";
    const ta = pop.querySelector("textarea"); ta.value = isNew ? "" : c.text;
    const row = pop.querySelector(".rv-row");
    const bSave = btn(isNew ? "Comment" : "Save"), bCancel = btn("Cancel");
    if (!isNew) { const bDel = btn("Resolve"); bDel.title = "Delete this comment"; bDel.onclick = () => { comments = comments.filter((x) => x.id !== c.id); const el = elOf(c.k); if (el) paint(el); closePop(); saveComments(); }; row.appendChild(bDel); }
    row.appendChild(bCancel); row.appendChild(bSave);
    bCancel.onclick = closePop;
    bSave.onclick = () => {
      const text = ta.value.trim();
      if (!text) { ta.focus(); return; }
      if (isNew) {
        const nc = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), k: target.k, quote: target.quote, start: target.start, text: text };
        comments.push(nc); paint(elOf(target.k));
      } else c.text = text;
      closePop(); saveComments(); getSelection().removeAllRanges();
    };
    ta.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) bSave.click(); if (e.key === "Escape") closePop(); });
    pop.hidden = false;
    let rect = target ? target.rect : null;
    if (!rect) { const m = root.querySelector('mark.rv-c[data-c="' + c.id + '"]'); rect = (m || elOf(c.k)).getBoundingClientRect(); }
    place(pop, rect);
    root.querySelectorAll("mark.rv-c").forEach((m) => m.classList.toggle("rv-on", !isNew && m.dataset.c === c.id));
    ta.focus();
  }
  function closePop() { pop.hidden = true; root.querySelectorAll("mark.rv-on").forEach((m) => m.classList.remove("rv-on")); }
  root.addEventListener("click", (e) => {
    const m = e.target.closest("mark.rv-c");
    if (!m || (editing && getSelection().isCollapsed === false)) return;
    const c = comments.find((x) => x.id === m.dataset.c);
    if (c) openPop(c, null);
  });
  document.addEventListener("mousedown", (e) => { if (!pop.hidden && !pop.contains(e.target) && !e.target.closest("mark.rv-c")) closePop(); });

  // ---- drawer listing edits and comments
  const drawer = document.createElement("div");
  drawer.className = "rv-drawer"; drawer.hidden = true; drawer.setAttribute("role", "dialog"); drawer.setAttribute("aria-label", "Edits and comments");
  drawer.innerHTML = '<div class="rv-drawer-in"><div class="rv-drawer-head"><b>Edits and comments</b><span class="rv-drawer-btns"></span></div>' +
    '<div class="rv-status" style="opacity:.75">Copy the list and paste it into the chat.</div><div class="rv-list" style="display:grid;gap:8px"></div></div>';
  document.body.appendChild(drawer);
  const dCopy = btn("Copy all"), dDiscard = btn("Discard all edits"), dClose = btn("Close");
  [dCopy, dDiscard, dClose].forEach((b) => drawer.querySelector(".rv-drawer-btns").appendChild(b));

  function edits() {
    return [...cur.keys()].sort((a, b) => a - b).map((k) => ({ k: k, section: orig.get(k).section, before: orig.get(k).text, after: cur.get(k) || "(deleted)" }));
  }
  function commentList() {
    return comments.slice().sort((a, b) => a.k - b.k || a.start - b.start).map((c) => ({ id: c.id, k: c.k, section: (orig.get(c.k) || {}).section || "", quote: c.quote, text: c.text, lost: !!c.lost }));
  }
  function markdown() {
    const e = edits(), c = commentList(), out = [];
    if (e.length) out.push("## Suggested edits", "", e.map((x, i) => (i + 1) + ". [" + x.section + "]\n   BEFORE: " + x.before + "\n   AFTER: " + x.after).join("\n\n"), "");
    if (c.length) out.push("## Comments", "", c.map((x, i) => (i + 1) + ". [" + x.section + '] on "' + x.quote + '"' + (x.lost ? " (text since edited)" : "") + "\n   " + x.text).join("\n\n"), "");
    return out.join("\n");
  }
  function refresh() {
    const n = cur.size, m = comments.length;
    bList.textContent = "Edits & comments" + (n || m ? " (" + n + " · " + m + ")" : "");
    bHide.hidden = !n; bUndo.disabled = !hist.length; bRedo.disabled = !fwd.length;
    if (!drawer.hidden) list();
  }
  function list() {
    const box = drawer.querySelector(".rv-list"), e = edits(), c = commentList();
    box.innerHTML = e.length || c.length ? "" : "<p>No edits or comments yet.</p>";
    e.forEach((x, i) => {
      const d = document.createElement("div"); d.className = "rv-chg";
      d.innerHTML = '<span class="rv-chg-sec">Edit ' + (i + 1) + " · " + esc(x.section) + '</span><div class="rv-chg-body" title="Jump to this passage">' +
        diff(x.before, x.after === "(deleted)" ? "" : x.after) + "</div>";
      const rj = btn("Reject this edit");
      rj.onclick = () => { record(x.k, cur.get(x.k), null, false); setText(x.k, null); draw(elOf(x.k)); saveEdits(); };
      d.querySelector(".rv-chg-body").onclick = () => { drawer.hidden = true; elOf(x.k).scrollIntoView({ block: "center", behavior: "smooth" }); };
      d.appendChild(rj); box.appendChild(d);
    });
    c.forEach((x, i) => {
      const d = document.createElement("div"); d.className = "rv-chg rv-com";
      d.innerHTML = '<span class="rv-chg-sec">Comment ' + (i + 1) + " · " + esc(x.section) + (x.lost ? " · quoted text since edited" : "") + "</span>" +
        '<div class="rv-chg-body" title="Jump to this comment"><i>“' + esc(x.quote) + "”</i><br>" + esc(x.text) + "</div>";
      const rs = btn("Resolve");
      rs.onclick = () => { comments = comments.filter((y) => y.id !== x.id); const el = elOf(x.k); if (el) paint(el); saveComments(); };
      d.querySelector(".rv-chg-body").onclick = () => {
        drawer.hidden = true;
        const target = root.querySelector('mark.rv-c[data-c="' + x.id + '"]') || elOf(x.k);
        target.scrollIntoView({ block: "center", behavior: "smooth" });
        setTimeout(() => openPop(comments.find((y) => y.id === x.id), null), 400);
      };
      d.appendChild(rs); box.appendChild(d);
    });
  }
  function setEditing(on) {
    editing = on;
    document.body.classList.toggle("rv-editing", on);
    root.querySelectorAll("[data-sg]").forEach((el) => { el.contentEditable = on ? "true" : "false"; });
    bEdit.setAttribute("aria-pressed", String(on));
    bEdit.textContent = on ? "✎ Stop suggesting" : "✎ Suggest edits";
    refresh();
  }
  bEdit.onclick = () => setEditing(!editing);
  bUndo.onclick = undo; bRedo.onclick = redo;
  bHide.onclick = () => { const h = !document.body.classList.contains("rv-hide-del"); document.body.classList.toggle("rv-hide-del", h); bHide.textContent = h ? "Show deletions" : "Hide deletions"; };
  bList.onclick = () => { drawer.hidden = false; list(); };
  dClose.onclick = () => (drawer.hidden = true);
  dDiscard.onclick = () => { edits().forEach((x) => { record(x.k, cur.get(x.k), null, false); setText(x.k, null); draw(elOf(x.k)); }); saveEdits(); };
  dCopy.onclick = () => {
    const text = "# Review\n\n" + (markdown() || "No edits or comments."), st = drawer.querySelector(".rv-status");
    const done = () => (st.textContent = "Copied. Paste it into the chat.");
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, () => window.prompt("Copy:", text));
    else window.prompt("Copy:", text);
  };
  // ---- PDF: print in the light theme with everything expanded, plus an appendix of the review notes
  let printState = null;
  function beforePrint() {
    if (printState) return;
    const ae = document.activeElement; if (ae && ae.dataset && ae.dataset.sg) ae.blur();
    const rootEl = document.documentElement, closed = [...document.querySelectorAll("details:not([open])")];
    printState = { theme: rootEl.getAttribute("data-theme"), closed: closed };
    rootEl.setAttribute("data-theme", "light");
    closed.forEach((d) => (d.open = true));
    pop.hidden = true; cbtn.hidden = true; drawer.hidden = true;
    const e = edits(), c = commentList();
    if (e.length || c.length) {
      const box = document.createElement("section");
      box.className = "rv-print-notes";
      let h = "<h2>Review notes</h2>";
      if (e.length) h += "<h3>Suggested edits</h3><ol>" + e.map((x) => '<li><div class="rv-sec">' + esc(x.section) + "</div>" + diff(x.before, x.after === "(deleted)" ? "" : x.after) + "</li>").join("") + "</ol>";
      if (c.length) h += "<h3>Comments</h3><ol>" + c.map((x) => '<li><div class="rv-sec">' + esc(x.section) + '</div><i>“' + esc(x.quote) + "”</i><br>" + esc(x.text) + "</li>").join("") + "</ol>";
      box.innerHTML = h;
      root.appendChild(box);
      printState.box = box;
    }
  }
  function afterPrint() {
    if (!printState) return;
    const rootEl = document.documentElement;
    if (printState.theme == null) rootEl.removeAttribute("data-theme"); else rootEl.setAttribute("data-theme", printState.theme);
    printState.closed.forEach((d) => (d.open = false));
    if (printState.box) printState.box.remove();
    printState = null;
  }
  window.addEventListener("beforeprint", beforePrint);
  window.addEventListener("afterprint", afterPrint);
  bPdf.onclick = () => { beforePrint(); window.print(); setTimeout(afterPrint, 500); };
  refresh();
  return { edits: edits, comments: commentList, markdown: markdown };
}
