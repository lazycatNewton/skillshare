#!/usr/bin/env python3
"""Extract the article body of saved HTML pages into markdown-ish text.

Scoping: pass the id pattern of the site's own content containers (usually the
TOC anchor targets). Everything outside them is treated as site chrome.

Usage:
  python html_to_structured.py raw/ch1.html --id-regex '^doc-section-\\d+$' \
      --extras 关键要点 结语 --out notes_raw/ch1.md
  python html_to_structured.py raw/*.html --id-regex '^doc-section-\\d+$' --outdir notes_raw

Requires beautifulsoup4 (+lxml):
  python3 -m venv .venv && .venv/bin/pip install -q beautifulsoup4 lxml
  .venv/bin/python html_to_structured.py ...
"""
import argparse
import os
import re
import sys

from bs4 import BeautifulSoup, NavigableString

DROP_TAGS = ["script", "style", "noscript", "svg", "nav", "header", "footer",
             "form", "button", "iframe", "template", "aside"]
DROP_RE = re.compile(r"(cookie|banner|newsletter|subscribe|sidebar|breadcrumb|"
                     r"table-of-contents|site-?nav|popup|modal|promo|share-|rating|comment)", re.I)

# h1..h6 and li are block-level: a wrapper div holding a heading must NOT be
# treated as a text leaf, or the headings vanish from the output.
BLOCK = {"p", "div", "ul", "ol", "table", "figure", "picture", "blockquote",
         "section", "article", "details", "summary", "h1", "h2", "h3", "h4",
         "h5", "h6", "li"}
DROP_BLOCK = list(BLOCK - {"div"})


def clean(soup):
    for t in soup.find_all(DROP_TAGS):
        t.decompose()
    for t in soup.find_all(True):
        if t.attrs is None:
            continue
        sig = " ".join([str(t.get("class") or ""), str(t.get("id") or ""),
                        str(t.get("data-testid") or "")])
        if sig.strip() and DROP_RE.search(sig):
            t.decompose()
    return soup


def inline_text(el):
    parts = []
    for d in el.descendants:
        if isinstance(d, NavigableString):
            s = re.sub(r"\s+", " ", str(d))
            if s.strip():
                parts.append(s)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def is_texty(el):
    """True when el is a leaf holding text, not a structural wrapper."""
    if el.find(DROP_BLOCK):
        return False
    kids = [c for c in el.find_all(True) if c.get_text(strip=True)]
    return len(kids) <= 1


def render(node, out):
    for el in node.children:
        if isinstance(el, NavigableString):
            continue
        name = (el.name or "").lower()
        if name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
            if txt:
                out.append("\n" + "#" * max(int(name[1]), 2) + " " + txt + "\n")
        elif name == "p":
            txt = inline_text(el)
            if txt:
                out.append(txt + "\n")
        elif name in ("ul", "ol"):
            items = el.find_all("li", recursive=False)
            if not items:
                render(el, out)
                continue
            for i, li in enumerate(items, 1):
                if li.find(["ul", "ol"]):
                    render(li, out)
                    continue
                txt = inline_text(li)
                if txt:
                    out.append((f"{i}. " if name == "ol" else "- ") + txt)
            out.append("")
        elif name == "table":
            for tr in el.find_all("tr"):
                cells = [inline_text(c) for c in tr.find_all(["td", "th"])]
                if any(cells):
                    out.append("| " + " | ".join(cells) + " |")
            out.append("")
        elif name == "blockquote":
            txt = inline_text(el)
            if txt:
                out.append("> " + txt + "\n")
        elif name in ("figure", "picture"):
            img = el.find("img")
            cap = el.find("figcaption")
            alt = re.sub(r"\s+", " ", (img.get("alt") or "")).strip() if img else ""
            label = inline_text(cap) if cap else alt
            if label:
                out.append(f"（图：{label}）")
        else:
            if not el.find("img") and is_texty(el):
                txt = inline_text(el)
                if len(txt) > 1:
                    out.append(txt + "\n")
            else:
                render(el, out)


def container_of(el):
    """Smallest ancestor adding no text beyond el's own — stops before the
    neighbouring section gets dragged in (a fixed-depth climb duplicates it)."""
    node = el
    base = el.get_text(" ", strip=True)
    while node.parent is not None and node.parent.get_text(" ", strip=True) == base:
        node = node.parent
    return node


def extract(html, id_regex, extras):
    soup = clean(BeautifulSoup(html, "lxml"))
    out = []
    scoped = False
    if id_regex:
        secs = {}
        pat = re.compile(id_regex)
        for e in soup.find_all(id=pat):
            m = re.search(r"(\d+)\s*$", e.get("id"))
            secs[int(m.group(1)) if m else len(secs)] = e
        if secs:
            scoped = True
            for i in sorted(secs):
                render(secs[i], out)
    if not scoped:
        cands = [c for c in soup.find_all("div") if c.find("h2") or c.find("article")]
        if cands:
            render(max(cands, key=lambda c: len(
                re.findall(r"[\u4e00-\u9fff]", c.get_text(" ", strip=True)))), out)
    for title in extras or []:
        for h in soup.find_all(["h2", "h3"]):
            if h.get_text(strip=True) == title:
                render(container_of(h), out)
                break
    text = "\n".join(out)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines, prev = [], None
    for ln in text.split("\n"):
        if ln.strip() and ln == prev:
            continue
        lines.append(ln)
        prev = ln
    return "\n".join(lines).strip() + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="+")
    ap.add_argument("--id-regex", default=None,
                    help="regex the site's content-container ids match")
    ap.add_argument("--extras", nargs="*", default=[],
                    help="heading texts of blocks that sit outside the containers")
    ap.add_argument("--out", help="output file (single input only)")
    ap.add_argument("--outdir", help="output dir; one .md per input")
    a = ap.parse_args()
    if not a.out and not a.outdir:
        sys.exit("--out or --outdir required")
    for path in a.html:
        text = extract(open(path, encoding="utf-8", errors="ignore").read(),
                       a.id_regex, a.extras)
        dest = a.out or os.path.join(a.outdir, os.path.splitext(os.path.basename(path))[0] + ".md")
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        open(dest, "w", encoding="utf-8").write(text)
        heads = [l for l in text.split("\n") if l.startswith("#")]
        print(f"{dest}: chars={len(text)} h2={sum(1 for h in heads if h.startswith('## '))}")
        for h in heads:
            print("   ", h)


if __name__ == "__main__":
    main()
