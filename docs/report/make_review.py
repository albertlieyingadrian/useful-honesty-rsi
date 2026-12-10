"""Build docs/report/review.html: the report with a feedback box after every section.

Copied from playground-ai-sandbagging (docs/reports/_templates/make_full_review.py and review-mode.js) and adapted
to this report: it reviews the whole page (there is no <article>), keeps charts and controls read-only, and maps that
repo's CSS variables onto this report's. Review mode works like Google Docs: "Suggest edits" edits the text in place
(deletions red, additions green, undo with Cmd/Ctrl+Z), and selecting text offers "Comment". Everything is saved in
the browser, and "Copy my feedback" copies it all as Markdown to paste in a PR comment or chat.

Usage: python3 docs/report/make_review.py   (rebuild after every change to index.html)
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = "uhr-report"

REVIEW_CSS = """<style id="review-css">
:root { --accent: var(--g1); --canvas: var(--bg); --panel: var(--soft); --ink-soft: var(--mute); }
.rv-box { margin: 1.5rem 0 2.5rem; padding: 0.8rem 1rem; border: 1px dashed var(--accent); border-radius: 6px;
  background: color-mix(in srgb, var(--accent) 6%, var(--canvas)); font-family: var(--font-mono, monospace); }
.rv-box label { display: block; font-size: 0.72rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--accent);
  margin-bottom: 0.4rem; }
.rv-box textarea { width: 100%; min-height: 4.5rem; box-sizing: border-box; font: inherit; font-size: 0.85rem; padding: 0.5rem;
  border: 1px solid var(--rule); border-radius: 4px; background: var(--canvas); color: var(--ink); resize: vertical; }
.rv-box.has-text { border-style: solid; }
.rv-bar { position: fixed; right: 16px; bottom: 16px; z-index: 50; display: flex; gap: 0.5rem; align-items: center;
  padding: 0.5rem 0.75rem; border: 1px solid var(--rule); border-radius: 999px; background: var(--canvas);
  box-shadow: 0 2px 12px rgb(0 0 0 / 0.15); font-family: var(--font-mono, monospace); font-size: 0.78rem; color: var(--ink-soft); }
.rv-bar button { font: inherit; padding: 0.3rem 0.8rem; border-radius: 999px; border: 1px solid var(--ink); background: var(--ink);
  color: var(--canvas); cursor: pointer; }
.rv-bar { flex-wrap: wrap; justify-content: flex-end; max-width: calc(100vw - 32px); }
.rv-bar .rv-sgbtn { background: transparent; color: var(--ink); border-color: var(--rule); }
.rv-bar .rv-sgbtn[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: var(--canvas); }
.rv-bar .rv-sgbtn:disabled { opacity: 0.4; cursor: default; }
</style>
"""

REVIEW_JS = """<script id="review-js">
(function () {
  var KEY = "__SLUG__-fullreview:";
  var article = document.querySelector("article") || document.body;
  var heads = Array.prototype.slice.call(article.querySelectorAll("h2[id], h3[id]"));
  var boxes = [];
  function store(k, v) { try { v ? localStorage.setItem(KEY + k, v) : localStorage.removeItem(KEY + k); } catch (e) {} }
  function load(k) { try { return localStorage.getItem(KEY + k) || ""; } catch (e) { return ""; } }
  function box(id, title) {
    var d = document.createElement("div");
    d.className = "rv-box";
    var l = document.createElement("label");
    l.textContent = "Feedback · " + title;
    var t = document.createElement("textarea");
    t.placeholder = "What's unclear, wrong, missing, or should be cut?";
    t.value = load(id);
    t.dataset.id = id; t.dataset.title = title;
    if (t.value) d.classList.add("has-text");
    t.addEventListener("input", function () { store(id, t.value.trim()); d.classList.toggle("has-text", !!t.value.trim()); count(); });
    l.htmlFor = t.id = "rv-" + id;
    d.appendChild(l); d.appendChild(t);
    boxes.push(t);
    return d;
  }
  // Heading text without the "#" anchor link report.js adds, with a space after the section number.
  function label(h) {
    var c = h.cloneNode(true);
    c.querySelectorAll("a").forEach(function (a) { if (a.textContent.trim() === "#") a.remove(); });
    c.querySelectorAll(".num").forEach(function (s) { s.textContent += " "; });
    return c.textContent.replace(/\\s+/g, " ").replace(/^#\\s*/, "").trim();
  }
  // Title, cover and key findings: before the first section heading.
  if (heads.length) heads[0].parentNode.insertBefore(box("top", "Title, cover and key findings"), heads[0]);
  // Each section: a box just before the next heading, or at the end of the article for the last one.
  heads.forEach(function (h, i) {
    var b = box(h.id, label(h));
    var next = heads[i + 1];
    if (next) next.parentNode.insertBefore(b, next); else article.appendChild(b);
  });
  article.appendChild(box("overall", "Overall"));
  var bar = document.createElement("div");
  bar.className = "rv-bar";
  var n = document.createElement("span");
  var btn = document.createElement("button");
  btn.type = "button"; btn.textContent = "Copy my feedback";
  bar.appendChild(n); bar.appendChild(btn); document.body.appendChild(bar);
  function count() { n.textContent = boxes.filter(function (t) { return t.value.trim(); }).length + " / " + boxes.length + " sections"; }
  count();
  // Review mode (review-mode.js): suggest edits in place and comment on selected text; saved under the same key prefix.
  var rv = typeof rvReview === "function" ? rvReview({ root: article, bar: bar, key: KEY + "review-mode", lock: ".fig,.nav,.theme,footer,svg" }) : null;
  btn.addEventListener("click", function () {
    var out = ["# Feedback: __TITLE__", ""];
    boxes.forEach(function (t) {
      if (t.value.trim()) out.push("## " + t.dataset.title + " (#" + t.dataset.id + ")", t.value.trim(), "");
    });
    if (rv && rv.markdown()) out.push(rv.markdown());
    var text = out.join("\\n");
    function done() { btn.textContent = "Copied ✓"; setTimeout(function () { btn.textContent = "Copy my feedback"; }, 1500); }
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () { window.prompt("Copy:", text); });
    else window.prompt("Copy:", text);
  });
})();
</script>
"""


def build() -> Path:
    html = (HERE / "index.html").read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", html, re.DOTALL).group(1).strip()
    html = re.sub(r"<title>(.*?)</title>", lambda m: f"<title>Review · {m.group(1)}</title>", html, count=1, flags=re.DOTALL)
    js = REVIEW_JS.replace("__SLUG__", SLUG).replace("__TITLE__", title.replace('"', '\\"'))
    review_mode = '<script id="review-mode-js">\n' + (HERE / "review-mode.js").read_text(encoding="utf-8") + "</script>\n"
    html = html.replace("</head>", REVIEW_CSS + "</head>", 1).replace("</body>", review_mode + js + "</body>", 1)
    out = HERE / "review.html"
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build().as_uri())
