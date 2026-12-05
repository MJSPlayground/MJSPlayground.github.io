#!/usr/bin/env python3
"""Dependency-free checks for generated routes, assets and legacy links."""
from hashlib import sha256
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse, urljoin, unquote
from urllib.request import urlopen
import subprocess
import sys
import functools
import build

ROOT = build.ROOT

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links, self.ids, self.h1 = [], set(), []
        self.lang = None
        self.in_h1 = False
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            assert a["id"] not in self.ids, f"Duplicate ID: {a['id']}"
            self.ids.add(a["id"])
        if tag == "h1":
            self.h1.append("")
            self.in_h1 = True
        for attr in ("href", "src"):
            if attr in a:
                self.links.append(a[attr])
        if tag == "img":
            assert "alt" in a, "Image lacks alt text"
    def handle_endtag(self, tag):
        if tag == "h1":
            self.in_h1 = False
    def handle_data(self, data):
        if self.in_h1:
            self.h1[-1] += data

def paths():
    result = [ROOT / "404.html", ROOT / "en/404.html",
              ROOT / "public/index.html", ROOT / "public/html/flowcash.html",
              ROOT / "public/html/flowcash-privacy.html"]
    for lang in build.LANGS:
        routes = ["/", "/apps/", "/games/", "/about/", "/support/", "/privacy/"]
        for p in build.CATALOG["products"]:
            base = build.product_path(p)
            routes += [base, base + "privacy/", base + "support/"]
            if p["accountRequired"]:
                routes.append(base + "delete-account/")
        result += [ROOT / build.route(lang,r).lstrip("/") / "index.html" for r in routes]
    return result

def location(path):
    rel = path.relative_to(ROOT).as_posix()
    return "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)

def main():
    build.validate_catalog()
    files = paths()
    hashes = {p: sha256(p.read_bytes()).digest() for p in files}
    subprocess.run([sys.executable, str(ROOT / "scripts/build.py")], check=True)
    assert hashes == {p: sha256(p.read_bytes()).digest() for p in files}, "Generated HTML out of date"
    parsed = {p: Page(p.read_text()) for p in files}
    for p, page in parsed.items():
        assert page.lang == ("en" if p.relative_to(ROOT).parts[0] == "en" else "es"), p
        assert len(page.h1) == 1 and not page.h1[0].strip().endswith("."), p
        assert "flowcash-preview.svg" not in p.read_text(), p
        for link in page.links:
            u = urlparse(urljoin(build.HOST + location(p), link))
            if u.netloc != "mjsplayground.github.io" or u.scheme != "https":
                continue
            target = ROOT / unquote(u.path).lstrip("/")
            if target.is_dir(): target /= "index.html"
            assert target.is_file(), f"{p.relative_to(ROOT)} -> {link} missing"
            if u.fragment and target in parsed:
                assert unquote(u.fragment) in parsed[target].ids, f"{p} -> {link}: missing fragment"
    for p in (ROOT/"support/index.html", ROOT/"en/support/index.html",
              ROOT/"apps/flowcash/support/index.html", ROOT/"en/apps/flowcash/support/index.html"):
        assert len([x for x in parsed[p].links if x.startswith("mailto:")]) == 1
    assert (ROOT/"public/html/flowcash-privacy.html").read_bytes() == (ROOT/"apps/flowcash/privacy/index.html").read_bytes()
    assert (ROOT/"content/flowcash/privacy.es.html").read_text() in (ROOT/"apps/flowcash/privacy/index.html").read_text()
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_): pass
    with ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            for p in files:
                with urlopen(f"http://127.0.0.1:{server.server_port}{location(p)}") as res:
                    assert res.status == 200 and res.read() == p.read_bytes(), p
            with urlopen(f"http://127.0.0.1:{server.server_port}/catalog.json") as res:
                assert res.read() == (ROOT/"catalog.json").read_bytes()
        finally: server.shutdown()
    print(f"OK: {len(files)} HTML routes, links, media, bilingual metadata, legacy policy, reproducible build and HTTP responses")

if __name__ == "__main__":
    main()
