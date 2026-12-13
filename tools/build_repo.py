#!/usr/bin/env python3
"""Build the Kodi add-on repository that GitHub Pages serves.

    python3 tools/build_repo.py [--out build/repo] [--base-url https://user.github.io/repo/]

The output works two ways:

* As a Kodi repository: repository.aurelia points at addons.xml and at the
  zips under <id>/<id>-<version>.zip, so Kodi installs the skin together with
  its font add-on and updates both.
* As a Kodi "File manager" source: every folder has an index.html that Kodi's
  HTTP directory parser can list, so "Install from zip file" can browse to the
  repository zip (or to the skin and font zips) directly.

Only the Python standard library is needed. Nothing here is generated from
scratch: run gen_xml.py / gen_windows.py / gen_media.py / build_fonts.py first
if their inputs changed.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import shutil
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_ID = "repository.aurelia"

# (folder, files and folders to package; None = the whole folder)
ADDONS = [
    (ROOT, ["addon.xml", "LICENSE", "colors", "fonts", "language", "media", "playlists", "resources", "xml"]),
    (ROOT / "addons" / "resource.font.aurelia", None),
    (ROOT / "addons" / "script.aurelia.helper", None),
    (ROOT / "addons" / REPO_ID, None),
]
JUNK = {".DS_Store", "Thumbs.db", "__pycache__", ".git"}


def manifest(folder: Path, base_url: str) -> tuple[str, str, str]:
    """Return (id, version, addon.xml text); the repository's URLs point at base_url."""
    text = (folder / "addon.xml").read_text(encoding="utf-8")
    root = ET.fromstring(text)
    addon_id, version = root.get("id"), root.get("version")
    if addon_id == REPO_ID:
        urls = {"info": "addons.xml", "checksum": "addons.xml.md5", "datadir": ""}
        for tag, name in urls.items():
            old = root.find(f"./extension/dir/{tag}").text
            text = text.replace(f">{old}<", f">{base_url}{name}<", 1)
    return addon_id, version, text


def files_of(folder: Path, include: list[str] | None) -> list[Path]:
    tops = [folder / name for name in include] if include else sorted(folder.iterdir())
    out = []
    for top in tops:
        if not top.exists():  # optional entries such as LICENSE
            continue
        paths = [top] if top.is_file() else sorted(p for p in top.rglob("*") if p.is_file())
        out += [p for p in paths if not JUNK & set(p.relative_to(folder).parts)]
    return out


def build_zip(folder: Path, include, addon_id: str, xml_text: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in files_of(folder, include):
            arc = f"{addon_id}/{path.relative_to(folder).as_posix()}"
            if path == folder / "addon.xml":
                zf.writestr(zipfile.ZipInfo(arc, time.localtime()[:6]), xml_text, zipfile.ZIP_DEFLATED)
            else:
                zf.write(path, arc)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    # Kodi reads the hash up to the first space; the file name after it is for people.
    dest.with_name(dest.name + ".sha256").write_text(f"{digest}  {dest.name}\n")


def copy_art(folder: Path, xml_text: str, dest: Path) -> None:
    """Kodi shows a repository add-on's art from <datadir>/<id>/<asset path>."""
    for node in ET.fromstring(xml_text).iterfind(".//assets/*"):
        if node.text and (folder / node.text).is_file():
            target = dest / node.text
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / node.text, target)


def size_of(path: Path) -> str:
    size = path.stat().st_size
    return f"{size / 1048576:.1f} MB" if size >= 1048576 else f"{size / 1024:.0f} KB"


def index_page(title: str, entries: list[tuple[str, str]], intro: str = "", parent: bool = False) -> str:
    """A listing Kodi can parse: each link's text must equal its href (folders end in /),
    and some text has to follow the link inside the row."""
    rows = []
    if parent:
        rows.append('<tr><td><a href="../">../</a></td><td></td></tr>')
    for href, note in entries:
        name = html.escape(href)
        rows.append(f'<tr><td><a href="{name}">{name}</a></td><td>{html.escape(note)}</td></tr>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body {{ background: #101010; color: #e6e6e6; font: 16px/1.6 system-ui, sans-serif; max-width: 860px; margin: 48px auto; padding: 0 24px; }}
h1 {{ font-weight: 600; }} a {{ color: #00a4dc; }} code {{ background: #222; padding: 2px 6px; border-radius: 4px; }}
table {{ border-collapse: collapse; width: 100%; }} td {{ padding: 8px 12px; border-bottom: 1px solid #262626; }}
td:last-child {{ color: #9a9a9a; text-align: right; white-space: nowrap; }}
</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
{intro}
<table>
{chr(10).join(rows)}
</table>
</body>
</html>
"""


def write_indexes(out: Path, title: str, intro: str) -> None:
    """Give every folder an index.html listing everything in it, like a server's
    directory listing. It must be complete: once Kodi has listed a folder it
    treats any file missing from that listing as nonexistent (its directory
    cache), so an unlisted addons.xml.md5 or .sha256 would fail to download."""
    for folder in [out] + sorted(p for p in out.rglob("*") if p.is_dir()):
        children = [p for p in folder.iterdir() if not p.name.startswith(".") and p.name != "index.html"]
        # zips first (what people come for), then folders, then the rest
        children.sort(key=lambda p: (p.suffix != ".zip", not p.is_dir(), p.name))
        entries = [(p.name + "/", "") if p.is_dir() else (p.name, size_of(p)) for p in children]
        top = folder == out
        page = index_page(title if top else folder.relative_to(out).as_posix(), entries,
                          intro if top else "", parent=not top)
        (folder / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "repo")
    parser.add_argument("--base-url", help="public URL of the output folder (default: from the repository add-on)")
    args = parser.parse_args()

    repo_xml = ET.parse(ROOT / "addons" / REPO_ID / "addon.xml").getroot()
    base_url = args.base_url or repo_xml.find("./extension/dir/datadir").text
    base_url = base_url.rstrip("/") + "/"

    out: Path = args.out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    manifests, repo_zip = [], None
    for folder, include in ADDONS:
        addon_id, version, xml_text = manifest(folder, base_url)
        name = f"{addon_id}-{version}.zip"
        dest = out / addon_id / name
        build_zip(folder, include, addon_id, xml_text, dest)
        copy_art(folder, xml_text, out / addon_id)
        manifests.append(xml_text.split("?>", 1)[1].strip() if xml_text.startswith("<?xml") else xml_text.strip())
        if addon_id == REPO_ID:
            repo_zip = dest
        print(f"{addon_id} {version}  {size_of(dest)}")

    # The repository zip also sits at the top, where "Install from zip file" starts.
    shutil.copy2(repo_zip, out / repo_zip.name)
    shutil.copy2(repo_zip.with_name(repo_zip.name + ".sha256"), out / (repo_zip.name + ".sha256"))

    addons_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + "\n".join(manifests) + "\n</addons>\n"
    (out / "addons.xml").write_text(addons_xml, encoding="utf-8")
    (out / "addons.xml.md5").write_text(hashlib.md5(addons_xml.encode("utf-8")).hexdigest() + "\n")
    (out / ".nojekyll").write_text("")

    intro = f"""<p>Kodi add-on repository for <b>Aurelia</b>, a Jellyfin-web inspired skin for Kodi 21 / 22.</p>
<ol>
<li>Kodi: <b>Settings → File manager → Add source</b>, enter <code>{html.escape(base_url)}</code>.</li>
<li><b>Settings → Add-ons → Install from zip file</b>, open that source and pick <code>{html.escape(repo_zip.name)}</code>
(allow <b>Unknown sources</b> when Kodi asks).</li>
<li><b>Install from repository → Aurelia Repository → Look and feel → Skin → Aurelia</b>.
The font and helper add-ons are installed with it.</li>
</ol>
<p>The repository also offers Jellyfin for Kodi and JellyCon (<b>Video add-ons</b>), downloaded from Jellyfin's own servers.</p>
<p>Source and instructions: <a href="https://github.com/Gladtbam/skin.aurelia">GitHub</a></p>"""
    write_indexes(out, "Aurelia for Kodi", intro)
    print(f"wrote {out} for {base_url}")


if __name__ == "__main__":
    main()
