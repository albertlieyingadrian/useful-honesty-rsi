"""Make the 2-page PDF plus its 1-page appendix: python3 docs/writeup/build.py"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PAGE = HERE / "index.html"


def chrome(*flags):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([CHROME, "--headless", f"--user-data-dir={tmp}", "--virtual-time-budget=10000", *flags, PAGE.as_uri()],
                       check=True, capture_output=True, timeout=90)


OUT = HERE / "writeup.pdf"
chrome("--no-pdf-header-footer", f"--print-to-pdf={OUT}")
pages = len(re.findall(rb"/Type\s*/Page\b", OUT.read_bytes()))
html = PAGE.read_text()
text = re.sub(r"<style.*?</style>|<svg.*?</svg>|<title>.*?</title>|<!--.*?-->|<[^>]+>", " ", html, flags=re.S)
print(f"{OUT}: {pages} page(s), {len(text.split())} words")
for t in re.findall(r"<mark>(.*?)</mark>", html, re.S):
    print("  still to confirm:", t)
if pages != 3:
    sys.exit("Wrong length: it must be 2 pages plus a 1-page appendix. Cut some text.")
