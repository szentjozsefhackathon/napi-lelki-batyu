#!/usr/bin/env python3
"""
dev_server.py - lokális fejlesztői webszerver.

A static/ mappát szolgálja ki (frontend + évi összesítők), de ha egy
kért fájl ott nem található, megnézi a napi_batyuk/ mappát is - így a
nap.html konkrét napi nézete (?date=YYYY-MM-DD, ami a YYYY-MM-DD.json-t
tölti be) lokálisan ugyanúgy működik, mint élesben (ahol a deploy a
napi_batyuk/ tartalmát bemásolja a static/ mellé).

Használat:
    python dev_server.py [port]
majd: http://localhost:<port>/naptar.html
"""

import http.server
import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(ROOT_DIR, "static")
NAPI_BATYUK_DIR = os.path.join(ROOT_DIR, "napi_batyuk")


class StaticAndNapiBatyukHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def translate_path(self, path):
        static_path = super().translate_path(path)
        if not os.path.exists(static_path):
            filename = os.path.basename(path.split('?', 1)[0].split('#', 1)[0])
            fallback_path = os.path.join(NAPI_BATYUK_DIR, filename)
            if os.path.exists(fallback_path):
                return fallback_path
        return static_path


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    with http.server.ThreadingHTTPServer(("", port), StaticAndNapiBatyukHandler) as httpd:
        print(f"Lokális fejlesztői szerver: http://localhost:{port}/naptar.html")
        print(f"  static/      -> {STATIC_DIR}")
        print(f"  napi_batyuk/ -> {NAPI_BATYUK_DIR}  (fallback, pl. YYYY-MM-DD.json)")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
