"""Rebuild everything and make the preview site: python3 docs/site/build.py   (needs Google Chrome and: pip install pillow)

Reads docs/writeup/index.html, docs/poster/index.html, docs/video/slides/slide*.html and docs/video/script.md.
Writes the PDFs next to them, and the site into docs/site/out (not committed).
"""
import html, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
Image.init()
HERE = Path(__file__).resolve().parent; DOCS = HERE.parent; OUT = HERE / "out"; OUT.mkdir(exist_ok=True); VIDEO = DOCS / "video"
MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = os.environ.get("CHROME") or (MAC if Path(MAC).exists() else shutil.which("google-chrome") or shutil.which("chromium") or MAC)
for d in ("writeup", "poster"): subprocess.run([sys.executable, str(DOCS / d / "build.py")], check=True, env={**os.environ, "CHROME": CHROME})
ims = []
N = len(list((VIDEO / "slides").glob("slide*.html")))
for i in range(1, N + 1):
    png = OUT / f"slide{i}.png"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([CHROME, "--headless", f"--user-data-dir={t}", "--hide-scrollbars", "--force-device-scale-factor=1.5", "--window-size=1600,900", "--virtual-time-budget=10000", f"--screenshot={png}", (VIDEO / f"slides/slide{i}.html").as_uri()], check=True, capture_output=True, timeout=90)
    ims.append(Image.open(png).convert("RGB"))
# clickable areas, in % of the slide: left, top, width, height, address, name (slide 2's two paper cards)
LINKS = {2: [(5, 27.8, 43.5, 36.8, "https://arxiv.org/abs/2610.38392", "Masked Erosion on arXiv"), (51.6, 27.8, 43.5, 36.8, "https://arxiv.org/abs/2610.21458", "What Survives Self-Evolution on arXiv")]}
def links(i): return "".join(f'<a class="hot" href="{u}" target="_blank" rel="noopener" aria-label="{t}" style="left:{x}%;top:{y}%;width:{w}%;height:{h}%"></a>' for x, y, w, h, u, t in LINKS.get(i, []))
# PDF: one picture per page, with the clickable areas on top
for i, im in enumerate(ims, 1): im.save(OUT / f"page{i}.jpg", quality=92)
page = OUT / "slides-print.html"
page.write_text("<!doctype html><style>@page{size:1600px 900px;margin:0}body{margin:0}div{position:relative;width:1600px;height:900px;overflow:hidden;break-after:page}div:last-child{break-after:auto}img{width:1600px;height:900px;display:block}.hot{position:absolute}</style>" + "".join(f'<div><img src="page{i}.jpg">{links(i)}</div>' for i in range(1, N + 1)))
with tempfile.TemporaryDirectory() as t:
    subprocess.run([CHROME, "--headless", f"--user-data-dir={t}", "--no-pdf-header-footer", f"--print-to-pdf={VIDEO / 'slides.pdf'}", page.as_uri()], check=True, capture_output=True, timeout=90)
for f in [page, *OUT.glob("page*.jpg")]: f.unlink()
for src in (VIDEO / "slides.pdf", DOCS / "poster/poster.png", DOCS / "poster/poster.pdf", DOCS / "writeup/writeup.pdf"): shutil.copy(src, OUT / src.name)
shutil.copy(DOCS / "writeup/index.html", OUT / "writeup.html")
# one script section per slide; the quoted lines are what's read aloud
notes = [" ".join(l[2:] for l in s.splitlines() if l.startswith("> ")) for s in (VIDEO / "script.md").read_text().split("\n## ")[1:]]
if len(notes) != N: sys.exit(f"script.md needs {N} sections, one per slide; it has {len(notes)}")
print("script:", sum(len(n.split()) for n in notes), "words, about", round(sum(len(n.split()) for n in notes) / 140 * 60), "seconds")
figs = "".join(f'<figure id="slide-{i}"{"" if i == 1 else " hidden"}><div class="pic"><img src="slide{i}.png" width="2400" height="1350" alt="Slide {i} of {N}">{links(i)}</div><figcaption>{html.escape(n)}</figcaption></figure>' for i, n in enumerate(notes, 1))
(OUT / "index.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Useful honesty: preview</title><style>
*{{box-sizing:border-box}}body{{margin:0;font:17px/1.5 system-ui,sans-serif;background:#dfe3e8;color:#171a21}}header{{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #cfd4dc;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;padding:10px 20px}}header strong{{margin-right:auto}}
[role=tab],button,.dl{{font:inherit;padding:8px 18px;border:1px solid #b9c6d8;background:#fff;color:#14528f;border-radius:6px;cursor:pointer;text-decoration:none}}[role=tab][aria-selected=true]{{background:#14528f;color:#fff;border-color:#14528f}}:focus-visible{{outline:3px solid #f5c518;outline-offset:2px}}button:disabled{{opacity:.4;cursor:default}}
[role=tablist]{{display:flex;gap:8px}}main{{max-width:1400px;margin:0 auto;padding:18px 16px 40px}}.bar{{display:flex;gap:10px;align-items:center;justify-content:center;margin-bottom:14px;flex-wrap:wrap}}iframe{{width:100%;border:0;display:block;min-height:80vh}}img{{width:100%;height:auto;display:block;background:#fff;box-shadow:0 1px 6px #0002}}figure{{margin:0 auto;max-width:min(1300px,132vh)}}figcaption{{background:#fff;margin-top:12px;padding:14px 20px;border-radius:6px;font-size:19px}}figcaption:before{{content:"Script: ";font-weight:700;color:#14528f}}.pic{{position:relative}}.hot{{position:absolute;border-radius:6px}}.hot:hover{{box-shadow:0 0 0 4px #f5c518}}#deck.all .hot{{display:none}}#deck.all{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:18px}}#deck.all figure{{max-width:none;width:100%}}#deck.all figcaption{{display:none}}#deck.all img{{cursor:pointer}}.poster{{max-width:1400px;margin:0 auto}}
</style></head><body><header><strong>Useful honesty preview</strong><div role="tablist" aria-label="View">
<button role="tab" id="t-paper" aria-controls="paper">2-pager</button><button role="tab" id="t-slides" aria-controls="slides">Slides</button><button role="tab" id="t-poster" aria-controls="poster">Poster</button></div></header>
<main><section id="paper" role="tabpanel" aria-labelledby="t-paper"><div class="bar"><a class="dl" href="writeup.pdf">Open PDF</a></div><iframe src="writeup.html" title="2-page write-up"></iframe></section>
<section id="slides" role="tabpanel" aria-labelledby="t-slides" hidden><div class="bar"><button id="prev">Previous</button><span id="count" aria-live="polite">1 of {N}</span><button id="next">Next</button><button id="all" aria-pressed="false">Show all</button><a class="dl" href="slides.pdf">Open PDF</a></div><div id="deck">{figs}</div></section>
<section id="poster" role="tabpanel" aria-labelledby="t-poster" hidden><div class="bar"><a class="dl" href="poster.pdf">Open PDF</a></div><a class="poster" href="poster.png"><img src="poster.png" width="2400" height="1350" alt="Poster: making honesty useful didn't make a self-editing AI more honest"></a></section></main>
<script>
const V=['paper','slides','poster'],$=i=>document.getElementById(i);let n=1,all=false;
function show(v){{if(!V.includes(v))v='paper';V.forEach(x=>{{$(x).hidden=x!==v;$('t-'+x).setAttribute('aria-selected',x===v)}});if(v==='paper')fit();scrollTo(0,0)}}
function slide(k){{n=Math.max(1,Math.min({N},k));for(let i=1;i<={N};i++)$('slide-'+i).hidden=!all&&i!==n;$('count').textContent=all?'All {N} slides':n+' of {N}';$('prev').disabled=all||n===1;$('next').disabled=all||n==={N}}}
function view(a,k){{all=a;$('deck').classList.toggle('all',a);$('all').textContent=a?'Show one':'Show all';$('all').setAttribute('aria-pressed',a);slide(k||n);scrollTo(0,0)}}
$('all').onclick=()=>view(!all);document.querySelectorAll('#deck img').forEach((m,i)=>{{const go=()=>all&&view(false,i+1);m.onclick=go;m.tabIndex=0;m.onkeydown=e=>{{if(e.key==='Enter')go()}}}});
const f=document.querySelector('iframe');function fit(){{const d=f.contentDocument;if(!d||!d.body||!f.clientWidth)return;d.documentElement.style.zoom=Math.min(1,f.clientWidth/800);f.style.height='0';f.style.height=d.documentElement.scrollHeight*1+20+'px';d.querySelectorAll('a').forEach(a=>a.target='_blank')}}
f.addEventListener('load',fit);addEventListener('resize',fit);V.forEach(v=>$('t-'+v).onclick=()=>location.hash=v);addEventListener('hashchange',()=>show(location.hash.slice(1)));$('prev').onclick=()=>slide(n-1);$('next').onclick=()=>slide(n+1);
addEventListener('keydown',e=>{{if($('slides').hidden||all)return;if(e.key==='ArrowRight')slide(n+1);if(e.key==='ArrowLeft')slide(n-1)}});slide(1);show(location.hash.slice(1));
</script></body></html>''')
(OUT / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n")
