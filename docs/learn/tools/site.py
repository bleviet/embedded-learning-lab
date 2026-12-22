#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=3", "pygments>=2.17"]
# ///
"""Build the interactive learning website from the Markdown in docs/learn/.

    uv run docs/learn/tools/site.py              # build into work/site/
    uv run docs/learn/tools/site.py --serve      # build, serve on :8000, rebuild on change

The Markdown files are the single source of truth. This script doesn't hold any
content: the navigation comes from the tables in README.md / README.de.md, the glossary
pop-ups from the glossary table there, the self-check cards from the <details> blocks,
the step checklists from the "Step N" headings. A paragraph that is only a link to a
file in scenes/*.json becomes a 3D model you can turn and step through; the JSON file
holds the model's floors, boxes and journeys in both languages. After you edit the Markdown, rebuild.

The look and the behaviour are in tools/site/site.css and tools/site/site.js.
The output is plain static files with relative links: open work/site/index.html
directly or put the folder on any web server.
"""
from __future__ import annotations

import argparse
import functools
import html
import http.server
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from markdown_it import MarkdownIt
from markdown_it.token import Token
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

LEARN = Path(__file__).resolve().parent.parent
REPO = LEARN.parent.parent
ASSETS = Path(__file__).resolve().parent / "site"
LANGS = ("en", "de")
MAX_SOURCE_BYTES = 400_000

UI = {
    "en": {
        "home": "Learning path", "search": "Search", "contents": "On this page",
        "prev": "Previous", "next": "Next", "files": "Files", "menu": "Chapters",
        "other": "More", "theme": "Light / dark", "source": "Source file",
        "progress": "chapters done", "site": "Embedded Learning Lab",
    },
    "de": {
        "home": "Lernpfad", "search": "Suchen", "contents": "Auf dieser Seite",
        "prev": "Zurück", "next": "Weiter", "files": "Dateien", "menu": "Kapitel",
        "other": "Weitere", "theme": "Hell / dunkel", "source": "Quelldatei",
        "progress": "Kapitel erledigt", "site": "Embedded Learning Lab",
    },
}
WARN_WORDS = ("careful", "warning", "caution", "achtung", "vorsicht", "warnung")
# a glossary term isn't linked when one of these follows ("register bank" is not a CPU register)
NOT_BEFORE = r"(?![ -]?(?:bank|file|map)\b)"


# --------------------------------------------------------------------------- model

@dataclass
class Page:
    src: Path
    lang: str
    out: str                      # path below the site root, POSIX
    kind: str                     # home | chapter | page
    cid: str = ""                 # chapter id: a1, h0, ...
    title: str = ""
    label: str = ""               # "H1"
    nav_title: str = ""           # the link text used in the README
    peer: "Page | None" = None
    tokens: list = field(default_factory=list)
    toc: list = field(default_factory=list)
    body: str = ""


@dataclass
class Term:
    key: str
    name: str
    meaning: str                  # HTML
    like: str                     # HTML


class Site:
    def __init__(self, out: Path):
        self.out = out
        self.md = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
        self.md.renderer.rules["fence"] = self.render_fence
        self.md.renderer.rules["image"] = self.render_image
        self.md.renderer.rules["heading_open"] = self.render_heading_open
        self.md.renderer.rules["heading_close"] = self.render_heading_close
        self.pages: dict[Path, Page] = {}
        self.nav: dict[str, list[tuple[str, list[Page]]]] = {}
        self.glossary: dict[str, list[Term]] = {}
        self.term_re: dict[str, re.Pattern | None] = {}
        self.term_key: dict[str, dict[str, str]] = {}
        self.search: dict[str, list[dict]] = {lang: [] for lang in LANGS}
        self.sources: dict[tuple[str, Path], str] = {}     # (lang, path) -> out, files and dirs
        self.done_sources: set[tuple[str, Path]] = set()
        self.tracked = tracked_files()
        self.warnings: list[str] = []

    # ----------------------------------------------------------------- discovery

    def discover(self) -> None:
        for lang in LANGS:
            readme = LEARN / ("README.md" if lang == "en" else f"README.{lang}.md")
            if readme.exists():
                self.pages[readme] = Page(readme, lang, f"{lang}/index.html", "home")
            for src in sorted((LEARN / lang).rglob("*.md")):
                rel = src.relative_to(LEARN).with_suffix(".html").as_posix()
                m = re.match(r"([a-z]\d+)-", src.name)
                self.pages[src] = Page(src, lang, rel, "chapter" if m else "page", m.group(1) if m else "")
        by_lang = {lang: [p for p in self.pages.values() if p.lang == lang] for lang in LANGS}
        for page in by_lang["en"]:
            if page.kind == "page":
                continue
            for other in by_lang["de"]:
                if other.kind == page.kind and other.cid == page.cid:
                    page.peer, other.peer = other, page
        loose = {lang: [p for p in by_lang[lang] if p.kind == "page"] for lang in LANGS}
        if len(loose["en"]) == len(loose["de"]):            # references.md <-> quellen.md
            for a, b in zip(loose["en"], loose["de"]):
                a.peer, b.peer = b, a

    def parse(self) -> None:
        for page in self.pages.values():
            page.tokens = self.md.parse(page.src.read_text(encoding="utf-8"))
            page.title = first_heading(page.tokens) or page.src.stem
        for lang in LANGS:
            home = next((p for p in self.pages.values() if p.lang == lang and p.kind == "home"), None)
            self.read_nav(lang, home)
            self.read_glossary(lang, home)

    def read_nav(self, lang: str, home: Page | None) -> None:
        """The chapter order and grouping are the tables of the README."""
        groups: list[tuple[str, list[Page]]] = []
        seen: set[Path] = set()
        heading, in_table = "", False
        toks = home.tokens if home else []
        for i, tok in enumerate(toks):
            if tok.type == "heading_open" and tok.tag in ("h2", "h3"):
                heading = re.sub(r"\s*\([^)]*\)\s*$", "", plain(toks[i + 1]))
            elif tok.type in ("table_open", "table_close"):
                in_table = tok.type == "table_open"
            elif tok.type == "inline" and in_table and tok.children:
                kids = tok.children
                for k, kid in enumerate(kids):
                    if kid.type != "link_open":
                        continue
                    target = self.target_of(home.src, kid.attrGet("href") or "")
                    page = self.pages.get(target) if target else None
                    if not page or page.kind != "chapter" or page.src in seen:
                        continue
                    seen.add(page.src)
                    end = next(j for j in range(k, len(kids)) if kids[j].type == "link_close")
                    page.nav_title = "".join(c.content for c in kids[k + 1:end])
                    page.label = page.cid.upper()
                    if not groups or groups[-1][0] != heading:
                        groups.append((heading, []))
                    groups[-1][1].append(page)
        rest = [p for p in self.pages.values() if p.lang == lang and p.kind == "chapter" and p.src not in seen]
        for page in rest:
            page.label, page.nav_title = page.cid.upper(), page.title
        if rest:
            groups.append((UI[lang]["other"], rest))
        self.nav[lang] = groups

    def read_glossary(self, lang: str, home: Page | None) -> None:
        """Terms come from the three-column table under the 'Glossar…' heading of the README."""
        terms: list[Term] = []
        toks = home.tokens if home else []
        in_glossary, cells = False, []
        for i, tok in enumerate(toks):
            if tok.type == "heading_open":
                in_glossary = "glossar" in plain(toks[i + 1]).lower()
            elif in_glossary and tok.type == "table_open":
                tok.attrSet("class", "glossary")
            elif in_glossary and tok.type == "tr_open":
                cells = []
            elif in_glossary and tok.type == "td_open":
                cells.append(toks[i + 1])
            elif in_glossary and tok.type == "tr_close" and len(cells) == 3:
                bold = re.search(r"\*\*(.+?)\*\*", cells[0].content)
                if not bold:
                    continue
                name = bold.group(1)
                like = cells[2].content.strip()
                terms.append(Term(slugify(name), name, self.md.renderInline(cells[1].content),
                                  "" if like in ("—", "-", "") else self.md.renderInline(like)))
        self.glossary[lang] = terms
        keys: dict[str, str] = {}
        parts: list[str] = []
        suffix = r"(?:s|es|e|n|en)?" if lang == "de" else r"s?"
        for term in terms:
            main, _, alias = term.name.partition(" (")
            names = [main.strip()]
            if re.fullmatch(r"[A-Z]{2,5}\)", alias):
                names.append(alias[:-1])
            for n in names:
                keys[n.lower()] = term.key
                body = re.escape(n) if n.isupper() else "(?i:" + re.escape(n) + ")"
                parts.append(body + suffix)
        parts.sort(key=len, reverse=True)
        self.term_key[lang] = keys
        self.term_re[lang] = (
            re.compile(r"(?<![\w-])(" + "|".join(parts) + r")(?![\w-])" + NOT_BEFORE) if parts else None)

    def key_for(self, lang: str, word: str) -> str | None:
        keys, w = self.term_key[lang], word.lower()
        for cut in (0, 1, 2):
            if (w[:len(w) - cut] if cut else w) in keys:
                return keys[w[:len(w) - cut] if cut else w]
        return None

    # --------------------------------------------------------------------- links

    def target_of(self, src: Path, href: str) -> Path | None:
        path = href.split("#", 1)[0]
        if not path or re.match(r"[a-z][a-z0-9+.-]*:", path, re.I):
            return None
        return Path(os.path.normpath(src.parent / path))

    def resolve(self, src: Path, lang: str, href: str) -> str | None:
        """Site-root-relative URL for a link written in src. None: no such target."""
        target = self.target_of(src, href)
        frag = "#" + href.split("#", 1)[1] if "#" in href else ""
        if target is None:
            return href
        if target in self.pages:
            return self.pages[target].out + frag
        if not target.exists() or REPO not in (target, *target.parents):
            return None
        if LEARN / "img" in target.parents and target.is_file():
            return target.relative_to(LEARN).as_posix()
        if target.is_file() and (target not in self.tracked or not is_text(target)):
            return None
        rel = target.relative_to(REPO).as_posix()
        out = f"{lang}/src/{rel}/index.html" if target.is_dir() else f"{lang}/src/{rel}.html"
        self.sources[(lang, target)] = out
        return out + frag

    # ---------------------------------------------------------------- rendering

    def render_markdown(self, tokens: list[Token], src: Path, lang: str, out: str,
                        *, terms: bool, index: Page | None = None) -> tuple[str, list]:
        """Rewrite links, add ids, glossary terms and callouts; return (html, toc)."""
        toc: list[tuple[int, str, str]] = []
        slugs: dict[str, int] = {}
        seen_terms: set[str] = set()
        section = {"slug": "", "title": "", "text": []}
        sections = [section]
        quote = 0
        for i, tok in enumerate(tokens):
            if tok.type in ("blockquote_open", "blockquote_close"):
                quote += tok.nesting
            if quote and tok.type == "inline" and tok.children:
                kids = [k for k in tok.children if k.type != "text" or k.content]
                # "> **Time:** ..." lines: one per line
                for a, b in zip(kids, kids[1:]):
                    if a.type == "softbreak" and b.type == "strong_open":
                        a.type = "hardbreak"
            if tok.type == "heading_open":
                text = plain(tokens[i + 1])
                slug = slugify(text)
                n = slugs.get(slug, 0)
                slugs[slug] = n + 1
                slug = f"{slug}-{n}" if n else slug
                tok.attrSet("id", slug)
                if tok.tag in ("h2", "h3"):
                    toc.append((int(tok.tag[1]), slug, text))
                if tok.tag == "h2":
                    seen_terms.clear()
                if tok.tag in ("h1", "h2", "h3"):
                    section = {"slug": slug if tok.tag != "h1" else "", "title": text, "text": []}
                    sections.append(section)
            elif tok.type == "blockquote_open":
                lead = plain(tokens[i + 2]).lower() if i + 2 < len(tokens) else ""
                tok.attrSet("class", "warn" if lead.startswith(WARN_WORDS) else "note")
            elif tok.type == "fence":
                section["text"].append(tok.content)
            elif tok.type == "html_block":
                section["text"].append(re.sub(r"<[^>]+>", " ", tok.content))
            elif tok.type == "inline" and tok.children:
                prev = tokens[i - 1]
                if prev.type != "heading_open":
                    section["text"].append(plain(tok))
                scene = self.scene_of(tok, src) if prev.type == "paragraph_open" else None
                if scene:
                    block = Token("html_block", "", 0)
                    block.content, text = self.render_scene(scene, plain(tok), lang)
                    section["text"].append(text)
                    tokens[i] = block
                    prev.hidden = tokens[i + 1].hidden = True
                    continue
                if (prev.type == "paragraph_open" and len(tok.children) == 1
                        and tok.children[0].type == "image"):
                    prev.hidden = tokens[i + 1].hidden = True        # <figure> can't sit in <p>
                self.rewrite_inline(tok, src, lang, out, seen_terms if terms and prev.type == "paragraph_open" else None)
        body = self.md.renderer.render(tokens, self.md.options, {"src": src, "lang": lang, "out": out})
        if index:
            for sec in sections:
                text = re.sub(r"\s+", " ", " ".join(sec["text"])).strip()
                if text or sec["slug"]:
                    self.search[lang].append({
                        "u": index.out + ("#" + sec["slug"] if sec["slug"] else ""),
                        "p": (index.label + " · " if index.label else "") + (index.nav_title or index.title),
                        "h": sec["title"], "t": text})
        return body, toc

    def rewrite_inline(self, tok: Token, src: Path, lang: str, out: str, seen: set | None) -> None:
        kids, new, depth, dead = tok.children, [], 0, []
        pattern = self.term_re.get(lang)
        for kid in kids:
            if kid.type == "link_open":
                depth += 1
                href = kid.attrGet("href") or ""
                url = self.resolve(src, lang, href)
                if url is None:
                    kid.tag, kid.attrs = "span", {"class": "nolink", "title": href}
                    dead.append(True)
                    self.note_dead(src, href)
                else:
                    dead.append(False)
                    if re.match(r"https?:", url):
                        kid.attrSet("target", "_blank")
                        kid.attrSet("rel", "noopener")
                        kid.attrSet("class", "ext")
                    elif not url.startswith(("#", "mailto:")):
                        page = self.pages.get(self.target_of(src, href))
                        if page and page.cid:
                            kid.attrSet("data-cid", page.cid)
                        url = relurl(out, url)
                    kid.attrSet("href", url)
            elif kid.type == "link_close":
                depth -= 1
                if dead.pop():
                    kid.tag = "span"
            elif kid.type == "image":
                url = self.resolve(src, lang, kid.attrGet("src") or "")
                kid.meta["url"] = url
            elif kid.type == "text" and depth == 0 and seen is not None and pattern:
                new.extend(self.mark_terms(kid, lang, pattern, seen))
                continue
            new.append(kid)
        tok.children = new

    def mark_terms(self, kid: Token, lang: str, pattern: re.Pattern, seen: set) -> list[Token]:
        """Wrap the first use of each glossary term per section in a pop-up trigger."""
        text, pos, parts = kid.content, 0, []
        for m in pattern.finditer(text):
            key = self.key_for(lang, m.group(1))
            if not key or key in seen:
                continue
            seen.add(key)
            if m.start() > pos:
                parts.append(text_token(text[pos:m.start()]))
            span = Token("html_inline", "", 0)
            span.content = f'<span class="term" tabindex="0" data-term="{key}">{html.escape(m.group(1))}</span>'
            parts.append(span)
            pos = m.end()
        if not parts:
            return [kid]
        if pos < len(text):
            parts.append(text_token(text[pos:]))
        return parts

    def scene_of(self, tok: Token, src: Path) -> Path | None:
        """The scene file, if this paragraph is nothing but a link to one."""
        kids = [k for k in tok.children if k.type != "text" or k.content.strip()]
        if len(kids) < 2 or kids[0].type != "link_open" or kids[-1].type != "link_close":
            return None
        if any(k.type == "link_open" for k in kids[1:]):
            return None
        target = self.target_of(src, kids[0].attrGet("href") or "")
        if target and target.parent == LEARN / "scenes" and target.suffix == ".json" and target.exists():
            return target
        return None

    def render_scene(self, path: Path, caption: str, lang: str) -> tuple[str, str]:
        """A 3D scene: its data for site.js, and the same content as plain HTML underneath."""
        def pick(node):
            if isinstance(node, dict):
                if set(node) <= set(LANGS) and lang in node:
                    return node[lang]
                return {k: pick(v) for k, v in node.items()}
            return [pick(v) for v in node] if isinstance(node, list) else node

        scene = pick(json.loads(path.read_text(encoding="utf-8")))
        rel = path.relative_to(REPO)
        boxes = {b["id"] for f in scene["floors"] for b in f["boxes"]}
        for f in scene["floors"]:
            f["note"] = self.md.renderInline(f.get("note", ""))
            for b in f["boxes"]:
                if b.get("note"):
                    b["note"] = self.md.renderInline(b["note"])
        plain_text, fallback = [caption], ""
        for p in scene["paths"]:
            items = ""
            for n, step in enumerate(p["steps"], 1):
                for ref in [step["at"], *step.get("lit", [])]:
                    if ref not in boxes:
                        sys.exit(f"{rel}: path '{p['id']}' step {n} names the unknown box '{ref}'")
                plain_text.append(step["text"])
                step["text"] = self.md.renderInline(step["text"])
                ins = f'<code>{html.escape(step["ins"])}</code> ' if step.get("ins") else ""
                items += f"<li>{ins}{step['text']}</li>"
            plain_text.append(p["label"])
            fallback += f"<h4>{html.escape(p['label'])}</h4><ol>{items}</ol>"
        data = json.dumps(scene, ensure_ascii=False).replace("</", "<\\/")
        return (f'<figure class="scene3d"><script type="application/json">{data}</script>'
                f'<div class="scene-plain">{fallback}</div>'
                f"<figcaption>{html.escape(caption)}</figcaption></figure>\n", " ".join(plain_text))

    def note_dead(self, src: Path, href: str) -> None:
        target = self.target_of(src, href)
        rel = target.relative_to(REPO).as_posix() if target and REPO in target.parents else href
        if not rel.startswith("work/"):                  # work/ is build output, expected to be absent
            self.warnings.append(f"{src.relative_to(REPO)}: link target not in the site: {href}")

    def render_heading_open(self, tokens, idx, options, env) -> str:
        tok = tokens[idx]
        return f'<{tok.tag} id="{html.escape(tok.attrGet("id") or "")}">'

    def render_heading_close(self, tokens, idx, options, env) -> str:
        tok = tokens[idx]
        slug = next(t.attrGet("id") for t in reversed(tokens[:idx]) if t.type == "heading_open")
        anchor = f'<a class="anchor" href="#{html.escape(slug)}" aria-label="Link">#</a>' if tok.tag != "h1" else ""
        return f"{anchor}</{tok.tag}>\n"

    def render_fence(self, tokens, idx, options, env) -> str:
        tok = tokens[idx]
        lang = (tok.info or "").strip().split()[0] if tok.info.strip() else ""
        if lang in ("", "text"):
            return f'<pre class="console"><code>{html.escape(tok.content)}</code></pre>\n'
        return code_html(tok.content, lexer_for(lang), lang)

    def render_image(self, tokens, idx, options, env) -> str:
        tok = tokens[idx]
        alt = html.escape(tok.content)
        url = tok.meta.get("url")
        if not url:
            self.warnings.append(f"{env['src'].relative_to(REPO)}: image not found: {tok.attrGet('src')}")
            return f'<span class="nolink">{alt}</span>'
        cap = f"<figcaption>{alt}</figcaption>" if alt else ""
        file = LEARN / url
        if file.name.startswith("anim-") and file.suffix == ".svg":
            svg = file.read_text(encoding="utf-8")
            svg = svg[svg.index("<svg"):]
            dur = re.search(r'dur="([\d.]+)s"', svg)
            prefix = "a" + slugify(file.stem) + "-"                 # ids must be unique in the page
            svg = re.sub(r'\bid="([^"]+)"', rf'id="{prefix}\1"', svg)
            svg = re.sub(r"url\(#([^)]+)\)", rf"url(#{prefix}\1)", svg)
            svg = re.sub(r'href="#([^"]+)"', rf'href="#{prefix}\1"', svg)
            svg = re.sub(r"<svg\b", f'<svg role="img" aria-label="{alt}"', svg, count=1)
            return (f'<figure class="anim" data-dur="{dur.group(1) if dur else 0}">'
                    f'<div class="stage">{svg}</div><div class="anim-ctl"></div>{cap}</figure>\n')
        return (f'<figure class="diagram"><img src="{html.escape(relurl(env["out"], url))}" alt="{alt}" '
                f'loading="lazy">{cap}</figure>\n')

    # -------------------------------------------------------------------- pages

    def build(self) -> None:
        final = self.out
        if not self.is_ours(final):
            time.sleep(2)                     # another build may be replacing it right now
            if not self.is_ours(final):
                sys.exit(f"{final} exists and is not a site built by this script; not deleting it")
        # Build next to the target and swap at the end, so a second build running at the
        # same time (make site-serve) never sees or deletes a half-written site.
        self.out = final.with_name(f"{final.name}.tmp-{os.getpid()}")
        shutil.rmtree(self.out, ignore_errors=True)
        (self.out / "assets").mkdir(parents=True)
        try:
            self.write_all()
            shutil.rmtree(final, ignore_errors=True)
            os.replace(self.out, final)
        finally:
            shutil.rmtree(self.out, ignore_errors=True)
            self.out = final

    @staticmethod
    def is_ours(path: Path) -> bool:
        try:
            # .nojekyll alone is not enough: any GitHub Pages folder can have one
            return (not path.exists() or not any(path.iterdir())
                    or ((path / ".nojekyll").exists() and (path / "assets" / "site.js").exists()))
        except OSError:
            return False

    def write_all(self) -> None:
        self.discover()
        self.parse()
        for page in self.pages.values():
            page.body, page.toc = self.render_markdown(
                page.tokens, page.src, page.lang, page.out, terms=page.kind != "home", index=page)
        for page in self.pages.values():
            self.write_page(page)
        while pending := set(self.sources) - self.done_sources:   # rendering a README can add more
            for key in sorted(pending, key=str):
                self.done_sources.add(key)
                self.write_source(*key)
        shutil.copytree(LEARN / "img", self.out / "img")
        for name in ("site.css", "site.js"):
            shutil.copy(ASSETS / name, self.out / "assets" / name)
        shutil.copytree(ASSETS / "fonts", self.out / "assets" / "fonts")
        light = HtmlFormatter(style="default").get_style_defs(".hl")
        dark = HtmlFormatter(style="github-dark").get_style_defs('[data-theme="dark"] .hl')
        (self.out / "assets" / "pygments.css").write_text(light + "\n" + dark, encoding="utf-8")
        for lang in LANGS:
            data = {t.key: {"n": t.name, "m": t.meaning, "l": t.like} for t in self.glossary[lang]}
            (self.out / "assets" / f"glossary-{lang}.js").write_text(
                "window.GLOSSARY=" + json.dumps(data, ensure_ascii=False) + ";", encoding="utf-8")
            (self.out / "assets" / f"search-{lang}.js").write_text(
                "window.SEARCH=" + json.dumps(self.search[lang], ensure_ascii=False) + ";", encoding="utf-8")
        (self.out / "index.html").write_text(REDIRECT, encoding="utf-8")
        (self.out / ".nojekyll").write_text("", encoding="utf-8")

    def write_page(self, page: Page) -> None:
        order = [p for _, group in self.nav[page.lang] for p in group]
        prev = nxt = None
        if page in order:
            i = order.index(page)
            prev = order[i - 1] if i else None
            nxt = order[i + 1] if i + 1 < len(order) else None
        toc = "".join(f'<li class="l{lvl}"><a href="#{html.escape(slug)}">{html.escape(text)}</a></li>'
                      for lvl, slug, text in page.toc)
        pager = ""
        if prev or nxt:
            ui = UI[page.lang]
            def card(p: Page | None, cls: str, word: str) -> str:
                if not p:
                    return "<span></span>"
                return (f'<a class="{cls}" href="{relurl(page.out, p.out)}"><small>{word}</small>'
                        f'<b>{p.label} · {html.escape(p.nav_title)}</b></a>')
            pager = f'<nav class="pager">{card(prev, "prev", ui["prev"])}{card(nxt, "next", ui["next"])}</nav>'
        done = '<div class="done-slot"></div>' if page.cid else ""
        self.emit(page.out, page.lang, page.title, f'<article class="prose">{page.body}</article>{done}{pager}',
                  toc=toc, cid=page.cid, kind=page.kind, active=page,
                  peer=page.peer.out if page.peer else f"{other_lang(page.lang)}/index.html",
                  label=(page.label + " · " if page.label else "") + (page.nav_title or page.title))

    def write_source(self, lang: str, path: Path) -> None:
        out = self.sources[(lang, path)]
        rel = path.relative_to(REPO).as_posix()
        crumbs = f'<p class="crumbs">{UI[lang]["source"] if path.is_file() else UI[lang]["files"]} · <code>{html.escape(rel)}</code></p>'
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            try:
                lexer = get_lexer_for_filename(path.name, text)
            except ClassNotFound:
                lexer = TextLexer()
            body = crumbs + code_html(text, lexer, lexer.name, lines=True)
        else:
            body = crumbs
            readme = path / "README.md"
            if readme.exists():
                tokens = self.md.parse(readme.read_text(encoding="utf-8"))
                body += self.render_markdown(tokens, readme, lang, out, terms=False)[0]
            files = sorted(f for f in self.tracked if path in f.parents and is_text(f) and f != readme)
            items = ""
            for f in files:
                url = self.resolve(path / "x", lang, f.relative_to(path).as_posix())
                if url:
                    items += f'<li><a href="{relurl(out, url)}"><code>{html.escape(f.relative_to(path).as_posix())}</code></a></li>'
            if items:
                body += f'<h2>{UI[lang]["files"]}</h2><ul class="files">{items}</ul>'
        peer = self.resolve(path / "x", other_lang(lang), ".") if path.is_dir() else \
            self.resolve(path, other_lang(lang), path.name)
        self.emit(out, lang, rel, f'<article class="prose source">{body}</article>',
                  peer=peer or f"{other_lang(lang)}/index.html", kind="source")

    def emit(self, out: str, lang: str, title: str, main: str, *, toc: str = "", cid: str = "",
             kind: str = "page", active: Page | None = None, peer: str = "", label: str = "") -> None:
        ui = UI[lang]
        root = relurl(out, "") or "./"
        home = next(p for p in self.pages.values() if p.lang == lang and p.kind == "home")
        nav = f'<a class="nav-home{" active" if active is home else ""}" href="{relurl(out, home.out)}">{ui["home"]}</a>'
        total = 0
        for heading, pages in self.nav[lang]:
            nav += f'<h2>{html.escape(heading)}</h2><ul>'
            for p in pages:
                total += 1
                cls = ' class="active" aria-current="page"' if p is active else ""
                nav += (f'<li><a{cls} data-cid="{p.cid}" href="{relurl(out, p.out)}">'
                        f'<span class="label">{p.label}</span><span>{html.escape(p.nav_title)}</span></a></li>')
            nav += "</ul>"
        extra = [p for p in self.pages.values() if p.lang == lang and p.kind == "page"]
        if extra:
            nav += '<ul class="extra">' + "".join(
                f'<li><a{" class=active" if p is active else ""} href="{relurl(out, p.out)}">{html.escape(p.title)}</a></li>'
                for p in extra) + "</ul>"
        other = other_lang(lang)
        page_html = TEMPLATE.format(
            lang=lang, title=html.escape(strip_tags(title)), site=ui["site"], root=root, cid=cid, kind=kind,
            label=html.escape(label, quote=True), total=total, nav=nav, main=main,
            toc=f'<aside class="toc"><h2>{ui["contents"]}</h2><ul>{toc}</ul></aside>' if toc else "",
            peer=relurl(out, peer), other=other.upper(), search=ui["search"], menu=ui["menu"],
            theme=ui["theme"], progress=ui["progress"], home=relurl(out, home.out), self=out)
        dest = self.out / out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_html, encoding="utf-8")


# ------------------------------------------------------------------------- helpers

def tracked_files() -> set[Path]:
    try:
        res = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "-co", "--exclude-standard"], capture_output=True, check=True)
        return {REPO / name for name in res.stdout.decode().split("\0") if name}
    except (OSError, subprocess.CalledProcessError):
        return {p for p in REPO.rglob("*") if p.is_file() and "work" not in p.relative_to(REPO).parts[:1]
                and ".git" not in p.parts}


def is_text(path: Path) -> bool:
    if path.suffix in (".svg", ".png", ".jpg", ".lock") or path.stat().st_size > MAX_SOURCE_BYTES:
        return False
    try:
        path.read_text(encoding="utf-8")
        return True
    except (UnicodeDecodeError, OSError):
        return False


def plain(tok: Token) -> str:
    """Visible text of an inline token."""
    if not tok.children:
        return tok.content if tok.type in ("text", "code_inline") else ""
    return "".join(c.content if c.type in ("text", "code_inline") else
                   " " if c.type in ("softbreak", "hardbreak") else
                   strip_tags(c.content) if c.type == "html_inline" else "" for c in tok.children)


def first_heading(tokens: list[Token]) -> str:
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag == "h1":
            return plain(tokens[i + 1])
    return ""


def slugify(text: str) -> str:
    """The anchor GitHub generates for a heading, so links work here and there."""
    text = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return text.replace(" ", "-")


def strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def text_token(content: str) -> Token:
    tok = Token("text", "", 0)
    tok.content = content
    return tok


def other_lang(lang: str) -> str:
    return "de" if lang == "en" else "en"


def relurl(from_out: str, to: str) -> str:
    """Relative URL from one site file to another, so the site works from any folder."""
    if re.match(r"[a-z][a-z0-9+.-]*:|#", to, re.I):
        return to
    path, sep, frag = to.partition("#")
    rel = posixpath.relpath(path or ".", posixpath.dirname(from_out) or ".")
    if not path:
        rel = "" if rel == "." else rel + "/"
    return rel + sep + frag


def lexer_for(name: str):
    try:
        return get_lexer_by_name({"asm": "gas", "dts": "devicetree"}.get(name, name))
    except ClassNotFound:
        return TextLexer()


def code_html(text: str, lexer, label: str, lines: bool = False) -> str:
    formatter = HtmlFormatter(nowrap=True)
    inner = highlight(text, lexer, formatter).rstrip("\n")
    if lines:
        inner = "".join(f'<span class="ln" id="L{n}">{line}\n</span>'
                        for n, line in enumerate(inner.split("\n"), 1))
    cls = "hl lines" if lines else "hl"
    return f'<pre class="{cls}" data-lang="{html.escape(label)}"><code>{inner}</code></pre>\n'


REDIRECT = """<!doctype html><meta charset="utf-8"><title>Embedded Learning Lab</title>
<script>
var l = localStorage.getItem("ell:lang") || ((navigator.language || "en").slice(0, 2) === "de" ? "de" : "en");
location.replace(l + "/index.html");
</script>
<p><a href="en/index.html">English</a> · <a href="de/index.html">Deutsch</a></p>
"""

TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {site}</title>
<script>document.documentElement.dataset.theme = localStorage.getItem("ell:theme") || "light";</script>
<link rel="stylesheet" href="{root}assets/pygments.css">
<link rel="stylesheet" href="{root}assets/site.css">
</head>
<body data-lang="{lang}" data-root="{root}" data-cid="{cid}" data-kind="{kind}" data-label="{label}" data-self="{self}">
<header class="topbar">
  <button class="icon" id="menu" aria-label="{menu}" title="{menu}">☰</button>
  <a class="brand" href="{home}">{site}</a>
  <div class="search"><input id="q" type="search" placeholder="{search}  ( / )" aria-label="{search}" autocomplete="off">
    <div id="hits" hidden></div></div>
  <a class="lang" href="{peer}" data-lang="{other}" title="Deutsch / English">{other}</a>
  <button class="icon" id="theme" aria-label="{theme}" title="{theme}">◐</button>
</header>
<div class="readbar"><i></i></div>
<div class="layout">
<nav class="sidebar" aria-label="{menu}">
  <div class="meter" data-total="{total}"><div class="bar"><i></i></div><span><b>0</b> / {total} {progress}</span></div>
  {nav}
</nav>
<main>{main}</main>
{toc}
</div>
<script src="{root}assets/glossary-{lang}.js"></script>
<script src="{root}assets/site.js"></script>
</body>
</html>
"""


# ----------------------------------------------------------------------------- cli

def build(out: Path) -> Site:
    started = time.time()
    site = Site(out)
    site.build()
    for line in sorted(set(site.warnings)):
        print("  warning:", line, file=sys.stderr)
    files = sum(1 for p in out.rglob("*.html"))
    print(f"  built {files} pages into {out} in {time.time() - started:.1f} s")
    return site


def snapshot() -> dict[Path, float]:
    files = [p for p in LEARN.rglob("*") if p.is_file() and p.suffix in (".md", ".svg", ".css", ".js", ".py", ".json")]
    return {p: p.stat().st_mtime for p in files}


def serve(out: Path, port: int) -> None:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

    handler = functools.partial(Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"  serving http://127.0.0.1:{port}/  (rebuilds when a file in docs/learn changes; Ctrl+C stops)")
    seen = snapshot()
    try:
        while True:
            time.sleep(1)
            now = snapshot()
            if now != seen:
                seen = now
                try:
                    build(out)
                except Exception as exc:                 # keep serving the last good build
                    print(f"  build failed: {exc!r}", file=sys.stderr)
    except KeyboardInterrupt:
        print()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "work" / "site", help="output folder (default: work/site)")
    ap.add_argument("--serve", action="store_true", help="serve the site and rebuild on change")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    build(args.out.resolve())
    if args.serve:
        serve(args.out.resolve(), args.port)


if __name__ == "__main__":
    main()
