"""Refresh the self-contained artwork in web/index.html. Not needed to run the app."""
import base64
import hashlib
import io
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "runs" / "authority-design"
ICONS = """megaphone users-three scroll note-pencil chats coins bank lectern pen-nib
buildings hand-coins identification-card file-magnifying-glass check-square user
gavel books scales user-check seal-check share-network graph arrows-out-simple
arrows-in-simple arrow-left list-magnifying-glass check-circle x-circle arrow-u-up-left""".split()


def fetch(name, url, digest):
    dest = CACHE / name
    data = dest.read_bytes() if dest.exists() else urlopen(url, timeout=30).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Check the source of {name} before updating the embedded assets.")
    if not dest.exists():
        dest.write_bytes(data)
    return data


def as_data(data):
    return base64.b64encode(data).decode("ascii")


def build():
    CACHE.mkdir(parents=True, exist_ok=True)
    icons = fetch("core.tgz", "https://registry.npmjs.org/@phosphor-icons/core/-/core-2.1.1.tgz",
                  "313332be6190b724da24107addd781799b48bf76b13963f24501112ffe1baadd")
    font = fetch("source-serif-4.tgz",
                 "https://registry.npmjs.org/@fontsource-variable/source-serif-4/-/source-serif-4-5.3.2.tgz",
                 "6b6db345f62d6ea1fa123f170825cf59c1cfb581f385968cd0fe288de1cb3c65")
    with tarfile.open(fileobj=io.BytesIO(icons)) as archive:
        license_text = archive.extractfile("package/LICENSE").read().decode().replace("\r", "")
        sprite = [f'<!-- Phosphor Icons 2.1.1\n{license_text}-->',
                  '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>']
        for name in ICONS:
            svg = archive.extractfile(f"package/assets/duotone/{name}-duotone.svg").read().decode()
            paths = svg.split(">", 1)[1].split("</svg>")[0]
            sprite.append(f'<symbol id="ph-{name}" viewBox="0 0 256 256">{paths}</symbol>')
        sprite.append("</defs></svg>")
    with tarfile.open(fileobj=io.BytesIO(font)) as archive:
        license_text = archive.extractfile("package/LICENSE").read().decode().replace("\r", "")
        face = archive.extractfile("package/files/source-serif-4-latin-wght-normal.woff2").read()
        styles = ["/* Source Serif 4 from Fontsource 5.3.2",
                  "Copyright 2014 The Source Serif 4 Project Authors (https://github.com/adobe-fonts/source-serif)",
                  license_text, "*/",
                  '@font-face{font-family:"Source Serif 4";font-weight:200 900;font-display:swap;'
                  'src:url(data:font/woff2;base64,' + as_data(face) + ') format("woff2")}']
    styles.append("/* Carol M. Highsmith, Gates Frontiers Fund Colorado Collection, Library of Congress */")
    for name, number, digest in (
        ("capitol", "48747", "1cd1d5287a6fe1bda90bf5c8bf172e00ab851d2fe9f7e8543942598c68fd6f68"),
        ("city", "33514", "e579c97c8cb740142f35fc06936ac50e481f1116cfefa9e36c68c2b85f3dad66"),
    ):
        url = f"https://cdn.loc.gov/service/pnp/highsm/{number[:3]}00/{number}r.jpg"
        image = fetch(number + ".jpg", url, digest)
        styles.append(f".govPhoto.{name}{{background-image:url(data:image/jpeg;base64,{as_data(image)})}}")

    template = ROOT / "web/index.html"
    text = template.read_text(encoding="utf-8")
    for tag, lines in [("style", styles), ("sprite", sprite)]:
        marker = "/* {} */" if tag == "style" else "<!-- {} -->"
        start, end = marker.format("authority-" + tag), marker.format("/authority-" + tag)
        before, tail = text.split(start)
        after = tail.split(end)[1]
        text = before + start + "\n" + "\n".join(lines) + "\n" + end + after
    template.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
