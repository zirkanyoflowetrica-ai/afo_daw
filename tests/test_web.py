"""WEB-01: la página se genera igual que está guardada, no pide nada a otros sitios y sus metadatos son correctos."""
import json
import re
import runpy
import xml.dom.minidom
from html.parser import HTMLParser
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web"
PAGES = {"index.html": "es", "en/index.html": "en"}


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def parse(name):
    s = (WEB / name).read_text(encoding="utf-8")
    p = P()
    p.feed(s)
    return s, p.tags


def test_guardada_es_la_generada():
    m = runpy.run_path(str(WEB / "build.py"))
    for name, lang in PAGES.items():
        assert (WEB / name).read_text(encoding="utf-8") == m["page"](m[lang.upper()]), f"{name}: ejecuta python web/build.py"
    es, en = m["ES"], m["EN"]
    for k in es:                                    # los dos idiomas dicen lo mismo
        assert type(es[k]) is type(en[k]) and (not isinstance(es[k], list) or len(es[k]) == len(en[k])), k


@pytest.mark.parametrize("name", PAGES)
def test_metadatos(name):
    s, tags = parse(name)
    title = re.search("<title>(.*?)</title>", s).group(1)
    meta = {a.get("name") or a.get("property"): a.get("content") for t, a in tags if t == "meta"}
    assert 30 <= len(title) <= 60 and 110 <= len(meta["description"]) <= 200, (len(title), len(meta["description"]))
    for k in ("og:title", "og:description", "og:url", "og:image", "twitter:card", "robots"):
        assert meta[k], k
    from PySide6.QtGui import QImage
    im = QImage(str(WEB / "img" / meta["og:image"].rsplit("/", 1)[1]))
    assert (im.width(), im.height()) == (1200, 630)
    links = [a for t, a in tags if t == "link"]
    assert {a.get("hreflang") for a in links if a["rel"] == "alternate"} == {"es", "en", "x-default"}
    assert next(a["href"] for a in links if a["rel"] == "canonical") == meta["og:url"]
    g = json.loads(re.search(r'application/ld\+json">(.*?)</script>', s, re.S).group(1))["@graph"]
    assert [x["@type"] for x in g] == ["SoftwareApplication", "WebSite", "FAQPage"]
    assert all(q["name"] in s for q in g[2]["mainEntity"])          # las preguntas de los datos están a la vista
    assert sum(t == "h1" for t, _ in tags) == 1 and all(a.get("alt") is not None for t, a in tags if t == "img")
    assert next(a for t, a in tags if t == "html")["lang"] == PAGES[name]


@pytest.mark.parametrize("name", PAGES)
def test_todo_es_propio_y_existe(name):
    s, tags = parse(name)
    base = (WEB / name).parent
    ids = {a["id"] for _, a in tags if "id" in a}
    for t, a in tags:
        src = a.get("src") or (a.get("href") if t == "link" and a["rel"] not in ("canonical", "alternate") else None)
        if src:
            assert not src.startswith(("http", "//")) and (base / src).is_file(), src
        if t == "a" and a["href"].startswith("#"):
            assert a["href"][1:] in ids, a["href"]
        assert not any(k.startswith("on") or k == "style" for k in a), a      # la política de la página los bloquea
    for k in re.findall(r'data-look="(\w+)"', s):
        assert (WEB / "img" / f"arreglo-{k}.webp").is_file(), k
    for u in re.findall(r"url\((.*?)\)", (WEB / "style.css").read_text(encoding="utf-8")):
        assert (WEB / u).is_file(), u


def test_mapa_y_peso():
    assert len(xml.dom.minidom.parse(str(WEB / "sitemap.xml")).getElementsByTagName("url")) == 2
    assert "Sitemap:" in (WEB / "robots.txt").read_text(encoding="utf-8")
    first = ["index.html", "style.css", "site.js", "img/arreglo-fabrica.webp", "fonts/SpaceGrotesk-Bold.ttf", "fonts/SpaceGrotesk-Medium.ttf"]
    assert sum((WEB / f).stat().st_size for f in first) < 500_000
