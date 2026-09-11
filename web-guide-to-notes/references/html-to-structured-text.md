# HTML → Structured Text: recon and validation

Depth notes for steps ②③④ of SKILL.md. Validated on React / CSS-in-JS doc sites
(hash class names like `css-1o3a84e-text`, all styling inline via CSS vars), so
class-name selectors are useless — scope by **id** and by **structure**.

## Finding the content boundary

1. Take the TOC anchors from the hub page. Anchor targets usually ARE the
   content containers: `href="...#doc-section-3"` → `id="doc-section-3"`.
2. Grep the raw HTML for repeated id patterns:
   `re.findall(r'id="([a-z0-9\-]*section[\-\d]*)"', html)`. A numbered family
   (`…-section-0..6`) is the article body; a single one-off id is usually a
   layout hook, not content.
3. Confirm the candidate by rendering ONLY it and reading the heading outline.
   If the outline equals the site's TOC, you have the boundary. If it looks like
   nav/promo, it is chrome.
4. Blocks that legitimately sit outside the numbered containers (key takeaways,
   conclusion, TL;DR boxes) are pulled by heading text through `--extras`.

## Chrome signatures (safe to drop)

- Author cards: avatar figures with `alt` like `X的画像` / `Portrait of X`, plus
  the role line (`撰稿人`, `审核人`, `作者`).
- Chapter nav lists: the chapter titles repeated with `01`–`10` labels near the
  top and bottom of the page.
- Reference lists (`引用值`/`References`) — a citation block, not essence.
- Promo/CTA sections, newsletter forms, "related reading" link clusters.
- Image captions and alt text: keep as `（图：…）` only when the alt carries the
  point; otherwise drop. Most figure alt text restates the paragraph.

## Structural traps

| Symptom in the extracted text | Cause | Fix |
|---|---|---|
| Paragraphs present, lists missing | List items live in `<div>`/inline-only subtrees | Emit text from leaf divs (no block descendant, ≤1 text-bearing child) |
| Headings missing entirely | Wrapper `<div>第N部分<h2>…</h2></div>` matched the text-leaf test | Treat `h1..h6`/`li` as block-level in the leaf test |
| A section duplicated at the end | Fixed-depth ancestor climb for an extra block | Climb while parent text == node text, then stop |
| Two list items merged into one line | Both items inside one wrapper the leaf test accepted | Recurse when an element holds ≥2 text-bearing child elements |
| Site nav / author name at top of file | Rendered the whole page instead of the containers | Scope by container id; do not line-filter chrome |

## Validating before you summarize

```python
# every H2/H3 in the extraction must exist in the site TOC, in order
heads = [l for l in text.split("\n") if l.startswith("#")]
missing = [t for t in toc_titles if not any(t in h for h in heads)]
assert not missing, missing
```

Then sanity-check volume: CJK-character count per chapter
(`len(re.findall(r"[\u4e00-\u9fff]", text))`). A chapter far below its siblings
means the container scope missed a section — the HTML is ~1 MB per page, so
"it downloaded fine" says nothing about coverage.

## Handing chapters to subagents

Pass each child: the raw file path, the target digest path, verbatim-heading rule,
what to drop, a length budget, and the output language. Numbers/labels the
extractor dropped (`第1部分`) get restored in the assembly script, not by the
children — otherwise every child invents its own numbering.
