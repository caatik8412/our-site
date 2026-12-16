#!/usr/bin/env python3
"""Builds the static site into ./dist.

Articles live in content/articles/*.md. An article goes live on its `date`
(IST) when the site is next built. The GitHub Action builds every Monday
morning and on every push, so dating an article in advance schedules it.
"""
import html, re, shutil, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
SITE_URL = "https://caatikbhayani.in"
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).date()


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"{path.name}: missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    for key in ("title", "date", "summary"):
        if not meta.get(key):
            raise SystemExit(f"{path.name}: front matter needs '{key}'")
    meta["date"] = datetime.strptime(meta["date"], "%Y-%m-%d").date()
    meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    meta["body_md"] = m.group(2)
    return meta


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*|#[^)\s]*)\)", r'<a href="\2">\1</a>', s)
    return s


def md(text):
    out, para, lst = [], [], None

    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    def flush_list():
        nonlocal lst
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
            lst = None

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush_para(); flush_list(); continue
        h = re.match(r"^(#{2,3})\s+(.*)", line)
        ul = re.match(r"^[-*]\s+(.*)", line)
        ol = re.match(r"^\d+[.)]\s+(.*)", line)
        if h:
            flush_para(); flush_list()
            n = len(h.group(1))
            out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
        elif ul or ol:
            flush_para()
            tag = "ul" if ul else "ol"
            if lst and lst[0] != tag:
                flush_list()
            lst = lst or (tag, [])
            lst[1].append((ul or ol).group(1))
        else:
            flush_list(); para.append(line.strip())
    flush_para(); flush_list()
    return "\n".join(out)


def fmt(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def card(a, root):
    t = html.escape(a["title"])
    tag = html.escape(a.get("tag", "Insights"))
    s = html.escape(a["summary"])
    return (
        f'<a href="{root}articles/{a["slug"]}/" style="flex:1 1 280px;min-width:0;background:#fff;border:1px solid #E6DCE8;'
        f'border-radius:12px;padding:28px;display:flex;flex-direction:column;gap:12px">'
        f'<span style="font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#8A5A12;font-weight:600">{tag} · {fmt(a["date"])}</span>'
        f'<h3 style="font-size:20px;line-height:1.3;color:#4A0638">{t}</h3>'
        f'<span style="font-size:15px;line-height:1.55;color:#4A3B4D">{s}</span></a>'
    )


def render(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    articles = []
    for p in sorted((ROOT / "content/articles").glob("*.md")):
        if p.name.startswith("_"):
            continue
        a = parse(p)
        if a.get("draft", "").lower() == "true" or a["date"] > TODAY:
            continue
        articles.append(a)
    articles.sort(key=lambda a: a["date"], reverse=True)

    year = str(TODAY.year)
    home = (ROOT / "template/index.tpl.html").read_text(encoding="utf-8")
    if articles:
        cards = "\n".join(card(a, "") for a in articles[:6])
    else:
        cards = '<p style="font-size:17px;color:#4A3B4D">New articles are published here every week.</p>'
    (DIST / "index.html").write_text(render(home, ARTICLES=cards, YEAR=year, ROOT=""), encoding="utf-8")

    atpl = (ROOT / "template/article.tpl.html").read_text(encoding="utf-8")
    for a in articles:
        d = DIST / "articles" / a["slug"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(render(
            atpl, LANG=a.get("lang", "en"), TITLE=html.escape(a["title"]), SUMMARY=html.escape(a["summary"], quote=True),
            TAG=html.escape(a.get("tag", "Insights")), DATE=fmt(a["date"]), BODY=md(a["body_md"]), YEAR=year, ROOT="../../"), encoding="utf-8")

    listing = ('<div style="display:flex;flex-wrap:wrap;gap:24px">' + "\n".join(card(a, "../") for a in articles) + "</div>") if articles \
        else "<p>New articles are published here every week.</p>"
    (DIST / "articles").mkdir(exist_ok=True)
    (DIST / "articles" / "index.html").write_text(render(
        atpl, LANG="en", TITLE="Insights", SUMMARY="Tax, GST and compliance articles, explained simply.", TAG="Articles",
        DATE=fmt(TODAY), BODY=listing, YEAR=year, ROOT="../").replace('<div class="art">', '<div>'), encoding="utf-8")

    urls = [""] + ["articles/"] + [f"articles/{a['slug']}/" for a in articles]
    sm = "".join(f"<url><loc>{SITE_URL}/{u}</loc></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", DIST / "CNAME")
    print(f"Built {len(articles)} article(s) for {TODAY}")


if __name__ == "__main__":
    sys.exit(main())
