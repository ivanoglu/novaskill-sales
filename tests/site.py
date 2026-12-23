"""Build a fresh static directory or verify a public deployment, byte for byte."""
import hashlib
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

PUBLIC = (
    "index.html", "styles.css", "app.js", "assets/n.svg",
    "assets/Manrope_400Regular.ttf", "assets/Manrope_700Bold.ttf", "assets/OFL.txt",
)


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = set()
        self.resources = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            assert values["id"] not in self.ids, "Duplicate id"
            self.ids.add(values["id"])
        for attr in ("src", "href"):
            if attr in values:
                link = values[attr]
                if link.startswith("#"):
                    self.links.add(link[1:])
                else:
                    self.resources.add(urlsplit(link).path)


def validate():
    doc = Document()
    doc.feed(Path("index.html").read_text(encoding="utf-8"))
    doc.close()
    assert doc.links <= doc.ids, "Unresolved fragment"
    css = Path("styles.css").read_text(encoding="utf-8")
    doc.resources.update(re.findall(r"url\(([^)]+)\)", css))
    assert doc.resources == set(PUBLIC) - {"index.html", "assets/OFL.txt"}, "Review public assets"
    for filename in PUBLIC:
        file = Path(filename)
        assert not file.is_symlink() and file.resolve().is_relative_to(Path.cwd().resolve())
        if file.suffix not in (".ttf", ".txt"):
            content = file.read_text(encoding="utf-8")
            if re.search(r"(?i)private key|gh[pousr]_|github_pat_|bearer\s+|[\w.+-]+@[\w.-]+\.\w+|(?:token|password|secret)\s*[:=]|[a-z]:[\\/]Users[\\/]", content):
                raise ValueError(f"Review sensitive content in {file}")


def build(directory):
    dest = Path(directory)
    dest.mkdir(parents=True, exist_ok=False)
    for name in PUBLIC:
        target = dest / name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(Path(name).read_bytes())
    print("Public files:", len(PUBLIC))


def verify(url):
    assert url.startswith("https://")
    for name in PUBLIC:
        path = "" if name == "index.html" else name
        if name in ("app.js", "styles.css"):
            path += "?v=5"
        start = time.monotonic()
        with urlopen(url.rstrip("/") + "/" + path, timeout=30) as response:
            data = response.read()
            assert response.status == 200 and response.url.startswith("https://")
            expected = Path(name).read_bytes()
            if not name.endswith(".ttf"):
                expected = expected.replace(b"\r\n", b"\n")
                data = data.replace(b"\r\n", b"\n")
            assert hashlib.sha256(data).digest() == hashlib.sha256(expected).digest(), name
            print(name, len(data), round((time.monotonic() - start)*1000), "ms",
                  response.headers.get("Cache-Control"), response.headers.get("Cache-Status"))


if __name__ == "__main__":
    validate()
    {"build": build, "verify": verify}[sys.argv[1]](sys.argv[2])
