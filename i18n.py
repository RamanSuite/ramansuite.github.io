"""The website in other languages: the site's own pages, translated sentence by sentence.

    python i18n.py extract      list every sentence to translate in i18n/source.json, and what each
                                language's table still lacks
    (build.py calls localize() at the end of every build)

How it works. A built English page is read and split into units: every element that holds text of
its own (a heading, a paragraph, a list item, a button, a card's title...), taken whole with its
inline markup, so a translation can reorder words around a <b> or a link. Icons inside a unit become
tokens (⟦1⟧, ⟦2⟧...) that the translation keeps. Attributes people read (placeholder, aria-label,
title, alt, the page description) are units too. Code and menu paths (<code>) stay in English: the
program itself is in English.

i18n/<lang>.json maps each English unit to its translation. A unit with no translation stays in
English, so a page is never broken by a missing line. Each language's pages are written under
<lang>/ at the same paths as the English ones; their links lead to the same language where a page
is translated, and to the English page (documentation, blog, license) where it is not.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent
I18N = SITE / "i18n"
try:                                   # the languages' own names, on a Windows console too
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# code, native name, the name in English
LANGS = [("hi", "हिन्दी", "Hindi"), ("zh", "简体中文", "Chinese (Simplified)"), ("ja", "日本語", "Japanese"),
         ("de", "Deutsch", "German"), ("fr", "Français", "French"), ("es", "Español", "Spanish")]
HTML_LANG = {"hi": "hi", "zh": "zh-Hans", "ja": "ja", "de": "de", "fr": "fr", "es": "es"}

# the pages that are translated (paths of the built English files)
SCOPE = ["index.html", "features/index.html", "tutorials/index.html", "examples/index.html", "help/index.html",
         "download/index.html", "changelog/index.html", "citation/index.html", "about/index.html",
         "contact/index.html", "privacy/index.html", "code-signing/index.html", "software/index.html", "404.html"]
FEATURE_SLUGS = ["spectral-processing", "peak-fitting", "guided-optimisation", "background-modelling",
                 "snapshots-comparison", "peak-tracking", "phonon-physics", "figures", "reporting"]
SCOPE += [f"features/{s}/index.html" for s in FEATURE_SLUGS]

SKIP = {"script", "style", "code", "pre", "svg", "kbd", "noscript"}
ATTRS = ("placeholder", "aria-label", "title", "alt")
# icons, images and the opening tag of a link become ⟦n⟧ tokens (a link's text and its </a> stay in
# the sentence, so a translation can move the link; its address is put back as it was)
TOKEN = re.compile(r"<(svg)\b.*?</svg>|<img\b[^>]*>|<a\b[^>]*>", re.S)


def _soup(text: str):
    from bs4 import BeautifulSoup
    return BeautifulSoup(text, "html.parser")


def _key(inner: str) -> tuple[str, list[str]]:
    """A unit's text as the tables know it: icons as ⟦n⟧ tokens, whitespace collapsed."""
    atoms = []

    def tok(m):
        atoms.append(m.group(0))
        return f"⟦{len(atoms)}⟧"
    k = TOKEN.sub(tok, inner)
    return re.sub(r"\s+", " ", k).strip(), atoms


def _units(soup):
    """Every element with text of its own, outermost first (a <b> in a <p> belongs to the <p>)."""
    from bs4 import NavigableString, Tag

    out = []

    def walk(el):
        for ch in el.children:
            if not isinstance(ch, Tag) or ch.name in SKIP or ch.get("translate") == "no":
                continue
            if "notranslate" in (ch.get("class") or []):
                continue
            own = any(isinstance(c, NavigableString) and c.strip() for c in ch.children
                      if not isinstance(c, Tag))
            if own:
                out.append(ch)
            else:
                walk(ch)
    walk(soup)
    return out


def _page_units(text: str):
    soup = _soup(text)
    units = []
    for el in _units(soup):
        k, _ = _key(el.decode_contents())
        if k and re.search(r"[A-Za-z]", k):
            units.append(k)
    for el in soup.find_all(True):
        if el.find_parent(attrs={"translate": "no"}) or el.get("translate") == "no":
            continue
        for a in ATTRS:
            v = el.get(a)
            if isinstance(v, str) and re.search(r"[A-Za-z]{2}", v):
                units.append(re.sub(r"\s+", " ", v).strip())
    m = soup.find("meta", attrs={"name": "description"})
    if m and m.get("content"):
        units.append(re.sub(r"\s+", " ", m["content"]).strip())
    return units


def extract() -> None:
    I18N.mkdir(exist_ok=True)
    seen, order = set(), []
    for rel in SCOPE:
        p = SITE / rel
        if not p.is_file():
            continue
        for u in _page_units(p.read_text(encoding="utf-8")):
            if u not in seen:
                seen.add(u)
                order.append(u)
    (I18N / "source.json").write_text(json.dumps(order, ensure_ascii=False, indent=1), encoding="utf-8")
    # the list a translator works from: id, then the English unit
    (I18N / "work.txt").write_text("".join(f"{uid(u)}\t{u}\n" for u in order), encoding="utf-8")
    words = sum(len(re.sub(r"<[^>]+>|⟦\d+⟧", " ", u).split()) for u in order)
    print(f"{len(order)} units, {words} words -> i18n/source.json")
    for code, native, _ in LANGS:
        table = _table(code)
        missing = [u for u in order if u not in table]
        print(f"  {code} {native}: {len(order) - len(missing)} translated, {len(missing)} to do")


def uid(unit: str) -> str:
    """A unit's short id: the tables are keyed by it, so a changed English sentence gets a new id and
    shows in English until it is translated again (never an outdated translation)."""
    import hashlib
    return hashlib.sha1(unit.encode("utf-8")).hexdigest()[:8]


def _table(code: str) -> dict:
    """{English unit: translation}, from i18n/<code>.json ({id: translation})."""
    f = I18N / f"{code}.json"
    by_id = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    src = I18N / "source.json"
    units = json.loads(src.read_text(encoding="utf-8")) if src.is_file() else []
    return {u: by_id[uid(u)] for u in units if uid(u) in by_id}


# ---------------------------------------------------------------------------------------------
def _target(rel: str, href: str) -> str | None:
    """The site path a relative link on page REL points to ("features/" -> "features/index.html")."""
    if not href or href.startswith(("#", "http:", "https:", "mailto:", "data:", "javascript:", "/")):
        return None
    u = urlsplit(href)
    if not u.path:
        return rel                                   # "?q=..." on the page itself
    parts = [s for s in Path(rel).parent.as_posix().split("/") if s not in ("", ".")]
    for seg in u.path.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    path = "/".join(parts)
    if u.path.endswith("/") or not path:
        path = (path + "/index.html") if path else "index.html"
    return path


def _relative(from_rel: str, to_path: str) -> str:
    """A link from the file FROM_REL to the site path TO_PATH, folders written as folders."""
    link = "../" * from_rel.count("/") + to_path
    if link.endswith("index.html"):
        link = link[:-len("index.html")] or "./"
    return link


def _menu(rel: str, here: str) -> str:
    """The language menu of page REL, shown in language HERE ("en" or a code)."""
    def url_for(code):
        page = rel if rel in SCOPE else "index.html"
        dest = page if code == "en" else f"{code}/{page}"
        cur = rel if here == "en" else f"{here}/{rel}"
        link = _relative(cur, dest)
        return "./" if link == "" else link
    items = [("en", "English", "English")] + LANGS
    links = "".join(
        f'<a href="{url_for(c)}" hreflang="{HTML_LANG.get(c, "en")}" lang="{HTML_LANG.get(c, "en")}"'
        f'{" aria-current=\"true\"" if c == here else ""}><span>{native}</span><small>{english}</small></a>'
        for c, native, english in items)
    label = dict((c, n) for c, n, _ in items)[here]
    return (f'<div class="lang dd" translate="no"><button class="lang-btn dd-btn" type="button" aria-expanded="false" '
            f'aria-controls="dd-lang" aria-label="Language: {label}">'
            f'<svg class="ic" width="20" height="20" viewBox="0 0 28 28" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="14" cy="14" r="10.5"/>'
            f'<path d="M3.5 14h21M14 3.5c3 3 4.4 6.6 4.4 10.5S17 21.5 14 24.5M14 3.5C11 6.5 9.6 10.1 9.6 14s1.4 '
            f'7.5 4.4 10.5"/></svg><span class="lang-code">{here.upper() if here != "en" else "EN"}</span></button>'
            f'<div class="dd-menu lang-menu" id="dd-lang">{links}</div></div>')


def localize() -> None:
    """Write every language's pages, and the language menu on every page."""
    from bs4 import NavigableString
    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html")
                   if not any(p.relative_to(SITE).as_posix().startswith(x + "/")
                              for x in ["development-docs", "pages", "partials", "help-overrides"]
                              + [c for c, _, _ in LANGS])
                   and "http-equiv=\"refresh\"" not in p.read_text(encoding="utf-8")[:600])
    # the English pages get the menu (and alternates where a translation exists)
    for rel in pages:
        p = SITE / rel
        t = p.read_text(encoding="utf-8")
        if "<!--LANG-->" not in t:
            continue
        alt = ""
        if rel in SCOPE:
            alt = "".join(f'<link rel="alternate" hreflang="{HTML_LANG[c]}" href="{_relative(rel, c + "/" + rel)}">'
                          for c, _, _ in LANGS)
        p.write_text(t.replace("<!--LANG-->", _menu(rel, "en")).replace("<!--ALT-->", alt), encoding="utf-8",
                     newline="\n")
    for code, native, english in LANGS:
        table = _table(code)
        done = 0
        for rel in SCOPE:
            src = SITE / rel
            if not src.is_file():
                continue
            soup = _soup(src.read_text(encoding="utf-8"))
            soup.html["lang"] = HTML_LANG[code]
            for el in _units(soup):
                k, atoms = _key(el.decode_contents())
                tr = table.get(k)
                if not tr:
                    continue
                tr = re.sub(r"⟦(\d+)⟧", lambda m: atoms[int(m.group(1)) - 1] if int(m.group(1)) <= len(atoms) else "", tr)
                el.clear()
                for node in list(_soup(tr).contents):
                    el.append(node)
                done += 1
            for el in soup.find_all(True):
                for a in ATTRS:
                    v = el.get(a)
                    if isinstance(v, str):
                        tv = table.get(re.sub(r"\s+", " ", v).strip())
                        if tv:
                            el[a] = tv
                # search on a translated page finds the translated words too
                if el.has_attr("data-k"):
                    el["data-k"] = (el["data-k"] + " " + el.get_text(" ", strip=True)).lower()
            m = soup.find("meta", attrs={"name": "description"})
            if m and m.get("content"):
                tv = table.get(re.sub(r"\s+", " ", m["content"]).strip())
                if tv:
                    m["content"] = tv
            for lk in soup.select('link[rel="alternate"]'):
                lk.decompose()
            out_rel = f"{code}/{rel}"
            # every relative link: to this language's page where there is one, else to the English page
            for el in soup.find_all(True):
                for a in ("href", "src", "action"):
                    v = el.get(a)
                    if not isinstance(v, str):
                        continue
                    path = _target(rel, v)
                    if path is None:
                        continue
                    frag = ("#" + v.split("#", 1)[1]) if "#" in v else ""
                    query = ("?" + v.split("?", 1)[1].split("#")[0]) if "?" in v else ""
                    dest = f"{code}/{path}" if path in SCOPE else path
                    el[a] = _relative(out_rel, dest) + query + frag
            # the language menu last, built for this page: its links already lead where they should
            # (rewritten above, "English" would have been sent back to this language's page)
            for old in soup.select("div.lang"):
                old.replace_with(_soup(_menu(rel, code)))
            html = str(soup)
            if rel == "404.html":   # its <base> already points at the site's top; keep its links from there
                html = html.replace('href="../', 'href="').replace('src="../', 'src="').replace('action="../', 'action="')
            o = SITE / out_rel
            o.parent.mkdir(parents=True, exist_ok=True)
            o.write_text(html, encoding="utf-8", newline="\n")
        print(f"   {code}/  {native}: {len(SCOPE)} pages, {done} units translated")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "extract":
        extract()
    else:
        print(__doc__)
