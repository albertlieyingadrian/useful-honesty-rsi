"""Make the poster PDF and PNG: python3 docs/poster/build.py"""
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


OUT = HERE / "poster.pdf"
chrome("--no-pdf-header-footer", f"--print-to-pdf={OUT}")
pages = len(re.findall(rb"/Type\s*/Page\b", OUT.read_bytes()))
html = PAGE.read_text()
text = re.sub(r"<style.*?</style>|<svg.*?</svg>|<title>.*?</title>|<!--.*?-->|<[^>]+>", " ", html, flags=re.S)
print(f"{OUT}: {pages} page(s), {len(text.split())} words")
chrome("--window-size=1600,900", "--hide-scrollbars", "--force-device-scale-factor=2", f"--screenshot={HERE / 'poster.png'}")
if pages != 1:
    sys.exit("Too long: it must be 1 page(s). Cut some text.")
