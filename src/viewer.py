"""Bundle all ten stills for offline viewing in a single HTML file."""

import base64

from encode import OUT
from survey import ROOT


def bundle():
    OUT.mkdir(parents=True, exist_ok=True)
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for i in range(1, 6):
        for label in ("source", "grade"):
            path = f"docs/{label}-{i}.jpg"
            if html.count(path) != 1:
                raise ValueError(f"Missing or duplicated viewer entry for {path}")
            data = base64.b64encode((ROOT / path).read_bytes()).decode("ascii")
            html = html.replace(path, "data:image/jpeg;base64," + data)
    dest = OUT / "Chroma-Viewer.html"
    dest.write_text(html, encoding="utf-8")
    print(dest)


if __name__ == "__main__":
    bundle()
