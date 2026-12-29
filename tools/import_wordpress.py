#!/usr/bin/env python3
"""Importe les concerts de l'ancien site WordPress (hotclubjazzlyon.com) vers Hugo.

Usage :
    python3 tools/import_wordpress.py                 # importe tout ce qui manque
    python3 tools/import_wordpress.py --images-depuis 2026-09-01

- Lit le sitemap de l'ancien site, télécharge chaque page concert (avec cache local),
  et écrit un fichier Markdown par concert dans content/agenda/<année>/.
- Les photos ne sont téléchargées que pour les concerts à partir de --images-depuis
  (pour garder le dépôt léger). Elles sont réduites à 1600 px.
- Un concert déjà présent (même ancienne adresse dans `aliases`) n'est jamais écrasé.

Dépendances : python3, pandoc, ImageMagick (`magick`).
"""
import argparse
import datetime as dt
import html
import json
import pathlib
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request

SITE = "https://www.hotclubjazzlyon.com"
SITEMAPS = [f"{SITE}/evenements-sitemap.xml", f"{SITE}/evenements-sitemap2.xml"]
UA = {"User-Agent": "Mozilla/5.0 (migration du site)"}
MOIS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "décembre": 12, "decembre": 12,
}
# Étiquettes déduites du style indiqué sur l'ancien site (modifiables ensuite à la main).
TAGS = [
    ("vocal", r"vocal"),
    ("big-band", r"big band"),
    ("swing", r"swing|new orleans|manouche|classique|standards|dixie"),
    ("bop", r"bop|coltran"),
    ("groove", r"groove|funk|fusion|soul|hip hop|rnb"),
    ("monde", r"latin|br[ée]sil|tango|cubain|oriental|arm[ée]nien|balkan|world|tzigane|europe de l|afro"),
    ("jazz-actuel", r"actuel|modern|contemporain|progressif|nu jazz|ouvert|open|[ée]lectro"),
]


def fetch(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", "replace")


def block(page, cls):
    m = re.search(r'<div[^>]*class="%s"[^>]*>(.*?)</div>' % re.escape(cls), page, re.S)
    return m.group(1).strip() if m else ""


def text(fragment):
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).replace("\u2060", "").strip()


def lines(fragment):
    fragment = re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", fragment)
    out = [text(l) for l in fragment.split("\n")]
    return [l for l in out if l and l not in ("–", "-")]


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:70].strip("-") or "concert"


def parse_date(s):
    m = re.search(r"(\d{1,2})(?:er)?\s+([a-zéûôA-Z]+)\s+(\d{4})", s)
    if not m or m.group(2).lower() not in MOIS:
        return None
    return dt.date(int(m.group(3)), MOIS[m.group(2).lower()], int(m.group(1)))


def to_markdown(fragment):
    if not fragment.strip():
        return ""
    r = subprocess.run(
        ["pandoc", "-f", "html", "-t", "gfm-raw_html", "--wrap=none"],
        input=fragment, capture_output=True, text=True, check=True,
    )
    md = r.stdout.replace("\u2060", "").replace("\\'", "'").replace('\\"', '"')
    md = re.sub(r"\n{3,}", "\n\n", md).strip()
    return md


def video_url(page):
    m = re.search(r'<div class="event-video">(.*?)</div>', page, re.S)
    if not m:
        return ""
    for url in re.findall(r'(?:data-wpfc-original-src|src)="([^"]+)"', m.group(1)):
        url = html.unescape(url)
        yt = re.search(r"youtube\.html#([\w-]{6,})", url) or re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{6,})", url)
        if yt and yt.group(1) != "videoseries":
            return f"https://www.youtube.com/watch?v={yt.group(1)}"
        pl = re.search(r"youtube\.com/embed/videoseries\?.*?list=([\w-]+)", url)
        if pl:
            return f"https://www.youtube.com/playlist?list={pl.group(1)}"
        vm = re.search(r"player\.vimeo\.com/video/(\d+)", url)
        if vm:
            return f"https://vimeo.com/{vm.group(1)}"
        sc = re.search(r"soundcloud\.com/player/\?.*?url=([^&]+)", url)
        if sc:
            return urllib.parse.unquote(sc.group(1))
    return ""


def q(s):
    """Chaîne YAML entre guillemets doubles."""
    return json.dumps(s, ensure_ascii=False)


def parse(page, old_url):
    title = text(block(page, "event-name"))
    date = parse_date(text(block(page, "event-date")))
    if not title or not date:
        return None
    ev = {"title": title, "date": date, "old": old_url}
    ev["soustitre"] = text(block(page, "event-name2"))
    ev["genre"] = text(block(page, "event-style2"))
    ev["musiciens"] = lines(block(page, "event-style"))
    ev["accroche"] = text(block(page, "event-slogan"))

    infos, tarif, gamme, heure = [], "", "", ""
    for l in lines(block(page, "event-details")):
        m = re.match(r"(?:Gamme|Tarifs?)\s+([^:]+?)\s*:\s*(.*€.*)$", l, re.I)
        if m and not tarif and m.group(1).lower() not in ("plein", "réduit", "reduit"):
            gamme, tarif = m.group(1).strip().capitalize(), m.group(2).strip()
            continue
        m = re.match(r"(?:Début d[eu] concert(?: à)?|HORAIRE\s*:)\s*(\d{1,2})\s*[hH]\s*(\d{2})?\.?$", l)
        if m and not heure:
            heure = f"{int(m.group(1))}h{m.group(2) or '00'}"
            continue
        if re.match(r"Ouverture des portes 1\s*h avant", l, re.I):
            continue  # affiché automatiquement par le site
        if "urlr.me" in l or "bit.ly" in l:
            l = "Adhésion obligatoire"
        infos.append(l)
    if not tarif:
        for l in list(infos):
            if "€" in l or re.match(r"(Gratuit|Entrée libre)", l, re.I):
                tarif = l
                infos.remove(l)
                break
    ev.update(tarif=tarif, gamme=gamme, heure=heure, infos=infos)

    m = re.search(r'<a[^>]*href="([^"]+)"[^>]*>\s*<div class="button-blue"', page)
    ev["billetterie"] = html.unescape(m.group(1)) if m else ""
    m = re.search(r"<div[^>]*data-wpfc-original-src='([^']+)'[^>]*class=\"event-img\"", page) or re.search(
        r'class="event-img"[^>]*url\(([^)]+)\)', page
    )
    ev["image_src"] = html.unescape(m.group(1)).strip("'\"") if m else ""
    ev["video"] = video_url(page)
    ev["liens"] = [html.unescape(u) for u in re.findall(r'href="([^"]+)"', block(page, "social-artiste"))]
    ev["body"] = to_markdown(block(page, "event-desc"))

    tags = []
    if re.search(r"\bjam\b", title, re.I):
        tags.append("jam")
    hay = (ev["genre"] + " " + title).lower()
    for tag, rx in TAGS:
        if re.search(rx, hay) and tag not in tags:
            tags.append(tag)
    if re.match(r"gratuit|entrée libre", tarif, re.I) or any(re.match(r"gratuit", i, re.I) for i in infos):
        tags.append("gratuit")
    ev["tags"] = tags
    return ev


def front_matter(ev, image):
    out = ["---", f"title: {q(ev['title'])}"]
    if ev["soustitre"]:
        out.append(f"soustitre: {q(ev['soustitre'])}")
    out.append(f"date: {ev['date'].isoformat()}")
    if ev["heure"]:
        out.append(f"heure: {q(ev['heure'])}")
    if ev["genre"]:
        out.append(f"genre: {q(ev['genre'])}")
    if ev["tags"]:
        out.append("tags: [" + ", ".join(ev["tags"]) + "]")
    if ev["gamme"]:
        out.append(f"gamme: {q(ev['gamme'])}")
    if ev["tarif"]:
        out.append(f"tarif: {q(ev['tarif'])}")
    if ev["billetterie"]:
        out.append(f"billetterie: {q(ev['billetterie'])}")
    if image:
        out.append(f"image: {q(image)}")
    for key in ("musiciens", "infos", "liens"):
        if ev[key]:
            out.append(f"{key}:")
            out += [f"  - {q(v)}" for v in ev[key]]
    if ev["video"]:
        out.append(f"video: {q(ev['video'])}")
    if ev["accroche"]:
        out.append(f"accroche: {q(ev['accroche'])}")
    out.append(f"aliases: [{q(urllib.parse.urlparse(ev['old']).path)}]")
    out.append("---")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    root = pathlib.Path(__file__).resolve().parent.parent
    ap.add_argument("--cache", default=str(root / ".cache-import"), help="dossier de cache des pages HTML")
    ap.add_argument("--images-depuis", default="2026-09-01", help="AAAA-MM-JJ : photos importées à partir de cette date")
    args = ap.parse_args()
    cache = pathlib.Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    img_since = dt.date.fromisoformat(args.images_depuis)
    content = root / "content" / "agenda"
    media = root / "assets" / "media" / "concerts"

    known = set()
    for f in content.rglob("*.md"):
        m = re.search(r'^aliases: \["([^"]+)"\]', f.read_text(encoding="utf-8"), re.M)
        if m:
            known.add(m.group(1))

    urls = []
    for sm in SITEMAPS:
        try:
            urls += re.findall(r"<loc>([^<]+)</loc>", fetch(sm))
        except Exception as e:  # noqa: BLE001
            print(f"sitemap illisible : {sm} ({e})", file=sys.stderr)
    urls = sorted(set(u for u in urls if "/evenements/" in u))
    print(f"{len(urls)} concerts dans le sitemap, {len(known)} déjà importés")

    done = skipped = 0
    for url in urls:
        path = urllib.parse.urlparse(url).path
        if path in known:
            continue
        cached = cache / (path.strip("/").split("/")[-1] + ".html")
        if not cached.exists() or cached.stat().st_size < 2000:
            try:
                cached.write_text(fetch(url), encoding="utf-8")
            except Exception as e:  # noqa: BLE001
                print(f"  échec {url} : {e}", file=sys.stderr)
                continue
        ev = parse(cached.read_text(encoding="utf-8", errors="replace"), url)
        if not ev:
            skipped += 1
            print(f"  ignoré (titre ou date introuvable) : {url}", file=sys.stderr)
            continue
        year = str(ev["date"].year)
        base = f"{ev['date'].isoformat()}-{slugify(ev['title'])}"
        target = content / year / f"{base}.md"
        n = 2
        while target.exists():
            target = content / year / f"{base}-{n}.md"
            n += 1
        image = ""
        if ev["image_src"] and ev["date"] >= img_since:
            dest = media / year / f"{target.stem}.jpg"
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(".tmp")
                try:
                    src = urllib.parse.quote(ev["image_src"], safe=":/%")
                    tmp.write_bytes(fetch(src, binary=True))
                    subprocess.run(
                        ["magick", f"{tmp}[0]", "-auto-orient", "-background", "white", "-flatten",
                         "-resize", "1600x1600>", "-strip", "-quality", "82", str(dest)],
                        check=True, capture_output=True,
                    )
                except Exception as e:  # noqa: BLE001
                    print(f"  photo non récupérée pour {target.name} : {e}", file=sys.stderr)
                finally:
                    tmp.unlink(missing_ok=True)
            if dest.exists():
                image = f"/media/concerts/{year}/{dest.name}"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(front_matter(ev, image) + "\n" + ev["body"] + "\n", encoding="utf-8")
        done += 1
    print(f"{done} concerts importés, {skipped} ignorés")


if __name__ == "__main__":
    main()
