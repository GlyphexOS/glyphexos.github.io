# glyphexos.github.io

The website of GlyphexOS: https://glyphexos.github.io

Plain HTML and one stylesheet, served by GitHub Pages. No JavaScript, no cookies, nothing loaded from elsewhere.

| | |
|---|---|
| `pages/` | the front page and the 404 page, by hand |
| `style.css`, `img/`, `fonts/` | the look; Noto Sans and Noto Serif (SIL Open Font License, `fonts/OFL.txt`) |
| `build.py` | writes everything else |
| `docs/`, `apps/`, `changelog/`, `index.html` | written by `build.py`. Don't edit them |

The guides are the Markdown files of the other repositories, so they are corrected there, not here:
[GlyphexOS](https://github.com/GlyphexOS/GlyphexOS) (`docs/`), [apps](https://github.com/GlyphexOS/apps) (`docs/`,
the policies) and [desktop](https://github.com/GlyphexOS/desktop). The list of pages is at the top of `build.py`.

```bash
# with GlyphexOS, GlyphexOS-apps, GlyphexOS-desktop and GlyphexOS-org (the .github repository) next to this folder
pip install markdown
./build.py
python3 -m http.server --directory . 8000
```

The screenshots in `img/` come from the GlyphexOS simulator (`make sim`).

The texts are under the licence of the repository they come from. The site's own code is GPL v3, like the rest.
