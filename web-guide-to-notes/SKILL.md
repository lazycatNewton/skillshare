---
name: web-guide-to-notes
description: "Digest a multi-page web guide into TOC-ordered notes."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Web, Notes, Digest, Extraction, TOC, Delegation]
    category: research
    related_skills: [blocked-page-recovery, grounded-citations]
---

# Web Guide → Hierarchical Notes

Turn a multi-page web resource (guide, docs site, tutorial series) into ONE file
that mirrors the **source's own table of contents**: chapter → section →
sub-section, headings kept verbatim and in source order, each carrying distilled
bullets. Not a translation dump, not a flat summary, not a per-page pile.

## Defaults for this user

- Language: 简体中文. Keep industry terms in English with a Chinese gloss at
  first mention — `SERP（搜索结果页）`, `backlink（反向链接）`.
- Deliver a FILE at the name/path the user gives (relative to cwd), and state
  its absolute path in the reply. Terminal output is plain text.
- 精华/要点 means distilled bullets: drop author bios, image captions, promo and
  testimonial blocks, "related reading" link piles, and marketing narrative.
  Keep definitions, mechanisms, numbers, concrete steps, tool names, conclusions.

## Procedure

### ① Recon the site — from raw HTML, not the reader

- `web_extract` the hub for a readable TOC, but enumerate the real URLs from the
  raw HTML: `curl -s -A "<desktop UA>" <hub> -o hub.html`, then
  `re.findall(r'href="(/zh/[a-z0-9\-]+)"', html)`.
  The rendered nav can silently omit a chapter that the href list still has —
  cross-check the counts (a 10-chapter guide that renders as 9 is the norm, not
  the exception).
- Look for `#anchor` variants in that link list. A "chapter" whose sub-items are
  anchors on one URL is ONE long page with sections, not N sub-pages — that
  decides the extraction unit before you write anything.
- Cache every page to `raw/<slug>.html` and never re-fetch. All iteration after
  this point is local and fast.

### ② Find the content boundary before writing an extractor

The TOC's anchor targets are usually the site's OWN content-container ids
(`id="doc-section-0"`, `#seo-guide-tracked-section-3`). Render only those
containers and the chrome problem disappears — author cards, site nav, the
chapter list, promos and reference lists all live outside them. Do not attempt
to filter chrome line-by-line; that never converges.

No such ids on the page? Fall back to "the container with the most CJK/word
characters", then compare its heading outline against the TOC before trusting it.

### ③ Parse with a real parser, run it from a project venv

```bash
python3 -m venv .venv && .venv/bin/pip install -q beautifulsoup4 lxml
```

The Hermes sandbox interpreter and `execute_code` do not carry `bs4` and cannot
see a project venv — run extractor scripts through `terminal()` with
`.venv/bin/python`, not through `execute_code`.

`scripts/html_to_structured.py` is the working extractor: container-id scoping,
chrome strip, h2–h6 / p / ul / ol / table / figure-alt → markdown-ish text, plus
"extra blocks" (key takeaways, conclusion) that sit outside the containers.

### ④ Extractor pitfalls — each one costs a debugging round

- **Text-bearing divs.** Modern front-ends render paragraphs AND numbered list
  items as `<div>` or inline-only subtrees. Emit their text when the element has
  no block-level descendant and at most one child element carrying text —
  otherwise every list in the guide silently disappears.
- **Headings inside wrapper divs.** The same text-leaf rule swallows a heading
  wrapped with a label (`<div>第1部分<h2>…</h2></div>`). The leaf test MUST treat
  `h1..h6` and `li` as block-level, or the output is paragraphs with **zero**
  headings — the failure looks like success.
- **Blocks outside the containers.** Capture them by climbing ancestors while
  the parent's text equals the node's text, then stop. A fixed 4–5 level climb
  drags in the neighbouring section and duplicates content.
- **Validate the outline, always.** Diff the extracted headings against the site
  TOC before any summarizing. Missing headings mean lost content, and no
  downstream step can recover it.

### ⑤ Distill with one subagent per chapter

- Fan the chapter files out to parallel subagents (10 concurrent is fine), each
  writing `notes/<slug>.md`. Children know nothing about your session, so the
  contract goes in the prompt: source path; source heading text and level
  preserved verbatim (no rewording, no renumbering, no added/removed levels);
  bullets per heading; what to drop; a length budget; the output language; and a
  `> 来源：<url>` first line.
- Keep raw text and digests in separate dirs (`notes_raw/` vs `notes/`) so a bad
  digest can never overwrite its source.
- Numbering labels (`第1部分`) are dropped by the extractor — restore the
  numbering during assembly, never inside the children.

### ⑥ Assemble mechanically

- Build the final file with a script, never by hand and never by asking a model
  to re-type headings: read digests in chapter order, drop each file's
  `> 来源` line, generate the TOC from the H2/H3 lines actually present in the
  digests, write the named output file.
- Verify: count H2s per chapter, grep the final file for every heading in the
  pre-assembly outline, and check no chapter came back short or empty.

### ⑦ Report

One short report: absolute path, chapter count, what was dropped, what is
unverified. No process narration.

## Pitfalls

- **Trusting `web_extract` alone on a multi-chapter guide.** It returns one page's
  prose and may drop nav links; the href scrape is the source of truth for scope.
- **Summarizing before the outline is verified.** Garbage extraction produces
  fluent, confident, incomplete notes — the worst failure mode here.
- **Letting each subagent choose its own heading levels.** Verbatim source
  headings make the assembled TOC correct by construction.
- **One flat mega-prompt instead of per-chapter children.** A single pass over
  hundreds of KB of text loses the tail; per-chapter children each hold their
  whole chapter.

## Supporting files

- `scripts/html_to_structured.py` — container-scoped HTML → markdown-ish text.
- `references/html-to-structured-text.md` — recon recipes, container discovery,
  outline validation, chrome signatures.
