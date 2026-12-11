# Submission files: where to edit

| To change | Edit |
|---|---|
| 2-page write-up | `docs/writeup/index.html` |
| Slides | `docs/video/slides/slide1.html` to `slide8.html` |
| Video script | `docs/video/script.md` (one section per slide; keep 8) |
| Poster | `docs/poster/index.html` |

1. Make a branch from `main`.
2. Edit the file. Leave the long `<svg` lines alone: they're the charts.
3. Rebuild the PDFs: `python3 docs/site/build.py` (needs Google Chrome and `pip install pillow`). It stops if the write-up isn't 2 pages.
4. Open `docs/site/out/index.html` to check it.
5. Open a pull request into `main`.

The [online preview](https://useful-honesty-writeup.pages.dev) doesn't update by itself. Republish with
`npx wrangler pages deploy docs/site/out --project-name useful-honesty-writeup --branch main` (Albert's Cloudflare account).
