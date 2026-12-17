#!/usr/bin/env python3
"""Builds the website from pages/ and from the guides of the GlyphexOS repositories.

    ./build.py            writes index.html, docs/, apps/, changelog/ next to this file

The guides are not copied by hand: they are read from ../GlyphexOS, ../GlyphexOS-apps,
../GlyphexOS-desktop and ../GlyphexOS-org, so they are edited only there. Links between them
become links between pages; links to anything else point to the file on GitHub.
Needs Python 3 with the 'markdown' package.
"""
import configparser
import html
import re
import shutil
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
UP = HERE.parent
REPOS = {  # folder next to this one -> GitHub repository
    "GlyphexOS": "GlyphexOS/GlyphexOS",
    "GlyphexOS-apps": "GlyphexOS/apps",
    "GlyphexOS-desktop": "GlyphexOS/desktop",
    "GlyphexOS-org": "GlyphexOS/.github",
}
SITE = "https://glyphexos.github.io"

# section, [(slug, repository folder, file, short title for the menu)]
DOCS = [
    ("Using it", [
        ("install", "GlyphexOS", "docs/guide/install.md", "Install"),
        ("first-steps", "GlyphexOS", "docs/guide/first-steps.md", "First steps"),
        ("books", "GlyphexOS", "docs/guide/books.md", "Books and the library"),
        ("files", "GlyphexOS", "docs/guide/files.md", "Getting files on and off"),
        ("apps", "GlyphexOS", "docs/guide/apps.md", "Apps and the App Store"),
        ("updates", "GlyphexOS", "docs/guide/staying-up-to-date.md", "Updates"),
        ("people", "GlyphexOS", "docs/guide/people.md", "People, locks, encryption"),
        ("vpn", "GlyphexOS", "docs/vpn.md", "VPN"),
        ("desktop", "GlyphexOS-desktop", "README.md", "GlyphexOS Desktop"),
        ("trouble", "GlyphexOS", "docs/guide/trouble.md", "When something goes wrong"),
        ("going-back", "GlyphexOS", "docs/guide/going-back.md", "Going back"),
        ("known-issues", "GlyphexOS", "docs/known-issues.md", "Known issues"),
    ]),
    ("Writing apps", [
        ("making-an-app", "GlyphexOS-apps", "docs/making-an-app.md", "Making an app"),
        ("sdk", "GlyphexOS", "docs/sdk/README.md", "The SDK at a glance"),
        ("tutorial", "GlyphexOS", "docs/sdk/tutorial.md", "Tutorial"),
        ("simulator", "GlyphexOS", "docs/sdk/simulator.md", "The simulator"),
        ("packages", "GlyphexOS", "docs/sdk/packages.md", "Packages"),
        ("ui-toolkit", "GlyphexOS", "docs/sdk/ui-toolkit.md", "The UI toolkit"),
        ("lua-api", "GlyphexOS", "docs/sdk/lua-api.md", "Lua API"),
        ("translations", "GlyphexOS", "docs/sdk/translations.md", "Translations"),
        ("notifications", "GlyphexOS", "docs/sdk/notifications.md", "Notifications"),
        ("files-api", "GlyphexOS", "docs/sdk/files.md", "Files"),
        ("filesystem", "GlyphexOS", "docs/sdk/filesystem.md", "File system layout"),
        ("settings", "GlyphexOS", "docs/sdk/settings.md", "Settings"),
        ("native", "GlyphexOS", "docs/sdk/native.md", "Native code"),
        ("annotations", "GlyphexOS", "docs/sdk/annotations.md", "Highlights and notes"),
        ("grayscale", "GlyphexOS", "docs/sdk/grayscale.md", "Gray pictures"),
        ("reading-managers", "GlyphexOS", "docs/sdk/reading-managers.md", "Reading managers"),
        ("home-managers", "GlyphexOS", "docs/sdk/home-managers.md", "Home managers"),
        ("lectern", "GlyphexOS", "docs/sdk/lectern.md", "Lectern"),
        ("atrium", "GlyphexOS", "docs/sdk/atrium.md", "Atrium"),
        ("app-repositories", "GlyphexOS", "docs/sdk/app-repositories.md", "App repositories"),
        ("your-own-repository", "GlyphexOS-apps", "docs/your-own-repository.md", "Your own repository"),
        ("browser", "GlyphexOS-apps", "docs/browser.md", "The Browser"),
        ("web-engine", "GlyphexOS-apps", "docs/web.md", "The web engine"),
        ("manga-sources", "GlyphexOS-apps", "docs/manga-sources.md", "Manga sources"),
    ]),
    ("Inside the system", [
        ("overview", "GlyphexOS", "docs/overview.md", "Overview"),
        ("architecture", "GlyphexOS", "docs/sdk/architecture.md", "Architecture"),
        ("building", "GlyphexOS", "docs/building.md", "Building"),
        ("system-updates", "GlyphexOS", "docs/updates.md", "How updates work"),
        ("display-refresh", "GlyphexOS", "docs/display-refresh.md", "Display refresh"),
        ("waveform", "GlyphexOS", "docs/waveform.md", "Waveforms"),
        ("power", "GlyphexOS", "docs/power.md", "Power"),
        ("wifi", "GlyphexOS", "docs/wifi.md", "Wi-Fi, FTP, USB"),
        ("storage", "GlyphexOS", "docs/storage.md", "Storage"),
        ("encryption", "GlyphexOS", "docs/encryption.md", "Encrypted homes"),
        ("users", "GlyphexOS", "docs/users.md", "Users and the lock"),
        ("clipboard", "GlyphexOS", "docs/clipboard.md", "Clipboard"),
        ("dictionaries", "GlyphexOS", "docs/dictionaries.md", "Dictionaries"),
        ("hardware", "GlyphexOS", "docs/hardware.md", "Hardware"),
    ]),
    ("The project", [
        ("contributing", "GlyphexOS", "CONTRIBUTING.md", "Contributing"),
        ("contributing-apps", "GlyphexOS-apps", "CONTRIBUTING.md", "Contributing apps"),
        ("policies", "GlyphexOS-apps", "POLICIES.md", "App policies"),
        ("ai", "GlyphexOS-apps", "AI.md", "AI"),
        ("security", "GlyphexOS-org", "SECURITY.md", "Security"),
        ("conduct", "GlyphexOS-org", "CODE_OF_CONDUCT.md", "Code of conduct"),
        ("logo", "GlyphexOS", "brand/README.md", "The logo"),
    ]),
]
BY_FILE = {(r, f): s for _, items in DOCS for s, r, f, _ in items}
NAV = [("Install", "/docs/install/"), ("Guides", "/docs/"), ("Apps", "/apps/"), ("Changelog", "/changelog/"),
       ("Develop", "/docs/making-an-app/")]


def esc(s):
    return html.escape(s, quote=True)


def page(title, body, path, desc="", wide=False):
    nav = "".join(f'<a href="{u}"{" aria-current=page" if path.startswith(u) and u != "/" else ""}>{n}</a>' for n, u in NAV)
    full = "GlyphexOS" if title == "GlyphexOS" else f"{title} · GlyphexOS"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc or 'An operating system for the Kobo Clara HD, written from scratch.')}">
<link rel="icon" href="/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:image" content="{SITE}/img/og.png">
</head>
<body>
<header class="top"><div class="bar{' wide' if wide else ''}">
<a class="brand" href="/"><img src="/img/mark.svg" alt="" width="28" height="28"><span>GlyphexOS</span></a>
<nav>{nav}<a href="https://github.com/GlyphexOS">GitHub</a></nav>
</div></header>
{body}
<footer><div class="bar{' wide' if wide else ''}">
<p>GlyphexOS is free software under the GNU GPL v3, made with AI (<a href="/docs/ai/">what that means</a>) and by one person who reads on it every day.
Not affiliated with Rakuten Kobo, E Ink or NXP. Kobo and Clara are trademarks of Rakuten Kobo Inc.</p>
<p><a href="https://github.com/GlyphexOS/glyphexos.github.io">Source of this site</a> · no cookies, no tracking, no fonts from elsewhere</p>
</div></footer>
</body>
</html>
"""


def github_url(repo, rel, anchor=""):
    kind = "tree" if (UP / repo / rel).is_dir() else "blob"
    return f"https://github.com/{REPOS[repo]}/{kind}/main/{rel}{anchor}"


def fix_links(htm, repo, src):
    base = (UP / repo / src).parent

    def one(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#|/)", url):
            return m.group(0)
        path, _, anchor = url.partition("#")
        anchor = "#" + anchor if anchor else ""
        target = (base / path).resolve()
        try:
            rel = target.relative_to((UP / repo).resolve()).as_posix()
        except ValueError:
            return m.group(0)
        slug = BY_FILE.get((repo, rel))
        if slug:
            return f'{attr}="/docs/{slug}/{anchor}"'
        if attr == "src" and target.exists():
            out = HERE / "docs" / "media" / repo / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(target, out)
            return f'src="/docs/media/{repo}/{rel}"'
        return f'{attr}="{github_url(repo, rel, anchor)}"'
    htm = re.sub(r'(href|src)="([^"]+)"', one, htm)
    # links that point at the site itself (written in the guides for GitHub readers)
    return htm.replace(f'href="{SITE}/', 'href="/')


def lists_need_space(text):
    """GitHub starts a list right after a line of text; Python-Markdown wants an empty line first."""
    out, fence, prev = [], False, ""
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"(- |\* |\d+\. )", line) and prev.strip() and not re.match(r"\s*(- |\* |\d+\. |\|)", prev) and not prev.startswith((" ", "#")):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def md(text):
    text = lists_need_space(text)
    m = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                          extension_configs={"toc": {"permalink": False}})
    return m.convert(text)


def first_para(text):
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if b and not b.startswith(("#", "|", "```", "<", "!", "-", "*", ">")):
            return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", re.sub(r"[*`_]", "", " ".join(b.split())))
    return ""


def short_text(s, n=150):
    if len(s) <= n:
        return s
    return s[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def sidebar(current):
    out = []
    for sec, items in DOCS:
        li = "".join(f'<li><a href="/docs/{s}/"{" aria-current=page" if s == current else ""}>{esc(t)}</a></li>' for s, _, _, t in items)
        out.append(f"<h2>{esc(sec)}</h2><ul>{li}</ul>")
    return '<nav class="side" aria-label="Guides">' + "".join(out) + "</nav>"


def build_docs():
    shutil.rmtree(HERE / "docs", ignore_errors=True)
    index = []
    for sec, items in DOCS:
        rows = []
        for slug, repo, src, short in items:
            text = (UP / repo / src).read_text()
            if src == "README.md" and repo == "GlyphexOS-desktop":
                text = re.sub(r"!\[[^\]]*\]\([^)]*\)\n", "", text)
            m = re.search(r"^# (.+)$", text, re.M)
            title = re.sub(r"[`*]", "", m.group(1).strip()) if m else short
            body = fix_links(md(text), repo, src)
            edit = f"https://github.com/{REPOS[repo]}/edit/main/{src}"
            crumb = f'<p class="crumb"><a href="/docs/">Guides</a> › {esc(sec)}</p>'
            art = (f'<div class="docs">{sidebar(slug)}<main class="prose">{crumb}{body}'
                   f'<p class="edit"><a href="{edit}">Improve this page on GitHub</a></p></main></div>')
            out = HERE / "docs" / slug / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(title, art, f"/docs/{slug}/", first_para(text), wide=True))
            rows.append(f'<li><a href="/docs/{slug}/">{esc(short)}</a><span>{esc(short_text(first_para(text)))}</span></li>')
        index.append(f'<section><h2>{esc(sec)}</h2><ul class="doclist">{"".join(rows)}</ul></section>')
    body = ('<div class="docs">' + sidebar("") + '<main class="prose"><h1>Guides</h1>'
            '<p class="lead">How to install and use GlyphexOS, how to write apps for it, and how it works inside. '
            'The same texts are in the repositories on GitHub.</p>' + "".join(index) + "</main></div>")
    (HERE / "docs" / "index.html").write_text(page("Guides", body, "/docs/", wide=True))


def version_key(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def build_changelog():
    notes = sorted((HERE.parent / "GlyphexOS" / "docs" / "release-notes").glob("*.md"), key=lambda p: version_key(p.stem), reverse=True)
    parts = []
    for p in notes:
        text = re.sub(r"<!--.*?-->", "", p.read_text(), flags=re.S)
        text = re.sub(r"^# .+\n", "", text, count=1)
        text = re.sub(r"^(#{1,5}) ", lambda m: "#" * min(6, len(m.group(1)) + 2) + " ", text, flags=re.M)
        parts.append(f'<section class="release" id="v{p.stem}"><h2><a href="#v{p.stem}">{p.stem}</a></h2>'
                     f'{fix_links(md(text), "GlyphexOS", "docs/release-notes/" + p.name)}</section>')
    body = ('<main class="narrow prose"><h1>Changelog</h1><p class="lead">What changed in GlyphexOS itself, newest first. '
            'Apps have their own notes, on the <a href="/apps/">apps page</a> and in the App Store. '
            'Downloads are on <a href="https://github.com/GlyphexOS/GlyphexOS/releases">GitHub</a>, but a reader '
            'updates itself.</p>' + "".join(parts) + "</main>")
    out = HERE / "changelog" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page("Changelog", body, "/changelog/", "What changed in each version of GlyphexOS."))
    return notes[0].stem if notes else "?"


CATS = ["Reading", "Internet", "Faith", "Tools", "Writing", "Drawing", "Pictures", "Games"]


def build_apps():
    src = UP / "GlyphexOS-apps" / "src"
    apps = []
    for man in sorted(src.glob("*/manifest.ini")):
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.read_string(re.sub(r"^\s*[;#].*$", "", man.read_text(), flags=re.M))
        a = dict(cp["package"])
        a["dir"] = man.parent.name
        log = man.parent / "CHANGELOG.md"
        m = re.search(r"^## .+?\n(.*?)(?=^## |\Z)", log.read_text(), re.S | re.M) if log.exists() else None
        a["news"] = md(m.group(1).strip()) if m else ""
        icon = man.parent / a.get("icon", "icon.png")
        if icon.exists():
            out = HERE / "apps" / "icons" / f"{a['dir']}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(icon, out)
        apps.append(a)
    secs = []
    for cat in CATS + sorted({a.get("category", "Tools") for a in apps} - set(CATS)):
        these = sorted((a for a in apps if a.get("category", "Tools") == cat), key=lambda a: a.get("name", "").lower())
        if not these:
            continue
        rows = "".join(
            f'<article class="app"><img src="/apps/icons/{a["dir"]}.png" alt="" width="56" height="56" loading="lazy">'
            f'<div><h3>{esc(a.get("name", a["dir"]))} <span class="ver">{esc(a.get("version", ""))}</span></h3>'
            f'<p>{esc(a.get("description", ""))}</p>'
            f'<details><summary>What is new</summary>{a["news"]}<p><a href="https://github.com/GlyphexOS/apps/blob/main/src/{a["dir"]}/CHANGELOG.md">All versions</a> · '
            f'<a href="https://github.com/GlyphexOS/apps/tree/main/src/{a["dir"]}">Source</a></p></details></div></article>'
            for a in these)
        secs.append(f'<section><h2>{esc(cat)}</h2><div class="apps">{rows}</div></section>')
    body = ('<main class="narrow"><div class="prose"><h1>Apps</h1><p class="lead">What the App Store on the reader offers. '
            'They are installed from there, with two taps; this page is to look around. '
            'All of them are free software, without advertising or tracking.</p>'
            '<p>Missing something? <a href="/docs/making-an-app/">Make it</a>, or publish apps from '
            '<a href="/docs/your-own-repository/">your own repository</a>.</p></div>' + "".join(secs) + "</main>")
    (HERE / "apps" / "index.html").write_text(page("Apps", body, "/apps/", "The apps of the GlyphexOS App Store."))
    return len(apps)


def build_pages(version, napps):
    for p in (HERE / "pages").glob("*.html"):
        text = p.read_text()
        m = re.match(r"<!--\s*title:\s*(.*?)\s*\|\s*desc:\s*(.*?)\s*-->\n", text)
        title, desc = (m.group(1), m.group(2)) if m else ("GlyphexOS", "")
        text = text[m.end():] if m else text
        text = text.replace("{{version}}", version).replace("{{apps}}", str(napps))
        name = "index.html" if p.stem == "index" else ("404.html" if p.stem == "404" else f"{p.stem}/index.html")
        out = HERE / name
        out.parent.mkdir(exist_ok=True)
        out.write_text(page(title, text, "/" if p.stem == "index" else f"/{p.stem}/", desc))


def main():
    brand = UP / "GlyphexOS" / "brand"
    (HERE / "img").mkdir(exist_ok=True)
    shutil.copyfile(brand / "favicon.svg", HERE / "img" / "favicon.svg")
    shutil.copyfile(brand / "glyphexos-mark.svg", HERE / "img" / "mark.svg")
    shutil.copyfile(brand / "glyphexos-mark-white.svg", HERE / "img" / "mark-white.svg")
    build_docs()
    version = build_changelog()
    napps = build_apps()
    build_pages(version, napps)
    print(f"site built: GlyphexOS {version}, {napps} apps, {sum(len(i) for _, i in DOCS)} guides")


main()
