#!/usr/bin/env python3
"""bio.cmdspace.work 영어 페이지 생성기 — /en, /en/about, /en/agents.

한국어 페이지(index.html, about.html, agents.html)가 정본이다. 영어 번역은 이미 각 요소의
data-en · data-en-html · data-title-en · data-desc-en · data-tags-en · data-label-en · data-alt-en · data-phases 에 있다.
이 스크립트는 그 영어를 서버 HTML 본문에 구워 en/ 아래에 쓴다. JS를 실행하지 않는 크롤러도 영어 본문을 읽는다.
영어 제목·설명·OG 문구와 JSON-LD 의 영어 값은 아래 PAGES · PERSON_EN 이 정본이다.

    python3 scripts/build-en.py          # en/index.html, en/about.html, en/agents.html 쓰기
    python3 scripts/build-en.py --check  # en/ 이 한국어 정본과 어긋나면 exit 1

한국어 페이지를 고친 뒤(agents 는 build-agents.py 다음) 실행한다.
"""
import json
import re
import sys
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://bio.cmdspace.work"
PERSON_ID = SITE + "/#person"

PERSON_EN = {
    "name": "Yohan Koo",
    "description": "Founder & Principal Context Architect of CMDSPACE. He designs enterprise AX and AI knowledge operations, and wrote the Obsidian book 옵시디언 프로페셔널 노트 (Obsidian Professional Note).",
}
KNOWS_ABOUT_EN = {"기업 AX": "Enterprise AX", "컨텍스트 아키텍처": "Context architecture", "지식관리": "Knowledge management"}

COMMON_META = {
    "author": "Yohan Koo (구요한)",
    "og:site_name": "Yohan Koo · CMDSPACE",
    "og:locale": "en_US",
    "og:locale:alternate": "ko_KR",
}

PAGES = [
    {
        "src": "index.html", "out": "en/index.html", "ko": "/", "en": "/en",
        "title": "Yohan Koo (구요한) · CMDSPACE — Enterprise AX & Context Architect",
        "meta": {
            "description": "Yohan Koo (구요한), Founder & Principal Context Architect of CMDSPACE. He designs knowledge, workflows and people together so AI takes hold in real enterprise work. Author of Obsidian Professional Note.",
            "keywords": "Yohan Koo, 구요한, CMDSPACE, enterprise AX, AI transformation, context architecture, Obsidian, knowledge management",
            "og:title": "Yohan Koo (구요한) — CMDSPACE",
            "og:description": "Enterprise AX and principal context architect. The knowledge structures that make AI work, and his public work, in one place.",
            "og:image:alt": "Yohan Koo (구요한) · CMDSPACE bio card",
            "twitter:title": "Yohan Koo (구요한) — CMDSPACE",
            "twitter:description": "Enterprise AX and principal context architect. The knowledge structures that make AI work, and his public work, in one place.",
            "twitter:image:alt": "Yohan Koo (구요한) · CMDSPACE bio card",
        },
    },
    {
        "src": "about.html", "out": "en/about.html", "ko": "/about", "en": "/en/about",
        "title": "Who Yohan Koo is · Yohan Koo (구요한) · CMDSPACE",
        "meta": {
            "description": "What Yohan Koo (구요한), founder of CMDSPACE, is good at and has done: AI education and coaching for executives, AI for researchers, knowledge structure design, tools and agents he built, measurement and evidence, and learning communities.",
            "og:title": "Who Yohan Koo is — CMDSPACE",
            "og:description": "He teaches, designs, and builds it himself. Executive AI education, AI for researchers, knowledge structure design, and building agents and tools, joined up in one person.",
            "og:image:alt": "Yohan Koo (구요한) · CMDSPACE",
            "twitter:title": "Who Yohan Koo is — CMDSPACE",
            "twitter:description": "He teaches, designs, and builds it himself. What he is good at and what he has done.",
        },
    },
    {
        "src": "agents.html", "out": "en/agents.html", "ko": "/agents", "en": "/en/agents",
        "title": "Agents & Harness · Yohan Koo (구요한) · CMDSPACE",
        "name": "Agents & Harness",
        "meta": {
            "description": "The structure, scale and highlights of the agent system Yohan Koo (구요한) of CMDSPACE runs: from Zotero sources to the harness, the 9Yohan specialist agents, skills and scheduled jobs.",
            "og:title": "Agents & Harness — Yohan Koo · CMDSPACE",
            "og:description": "Zotero sources, the harness, the 9Yohan specialist agents, skills and scheduled jobs: structure, scale and highlights.",
        },
    },
]

THEME_LABEL_EN = {"다크 모드로 전환": "Switch to dark mode", "다크 모드 전환": "Toggle dark mode"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
ATTR = re.compile(r"""(\s+)([^\s"'=<>/`]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'=<>`]+))?""")
HANGUL = re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]")
KOREAN_ALLOWED = ("구요한", "한국어")


def url(path):
    return SITE + path


class Node:
    def __init__(self, tag, attrs, start, open_end, parent):
        self.tag, self.attrs, self.start, self.open_end, self.parent = tag, dict(attrs), start, open_end, parent
        self.end = None
        self.changes = {}

    def classes(self):
        return (self.attrs.get("class") or "").split()

    def ancestor(self, pred):
        n = self.parent
        while n is not None and not pred(n):
            n = n.parent
        return n


class Tree(HTMLParser):
    """Elements with source offsets, so edits keep every untouched byte of the page."""

    def __init__(self, src):
        super().__init__(convert_charrefs=True)
        self.src = src
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", src)]
        self.nodes, self.stack = [], []
        self.feed(src)
        self.close()

    def _offset(self):
        line, col = self.getpos()
        return self.line_starts[line - 1] + col

    def _open(self, tag, attrs):
        start, text = self._offset(), self.get_starttag_text()
        if not self.src.startswith(text, start):
            raise ValueError(f"offset drift at <{tag}> ({start})")
        node = Node(tag, attrs, start, start + len(text), self.stack[-1] if self.stack else None)
        self.nodes.append(node)
        return node

    def handle_starttag(self, tag, attrs):
        node = self._open(tag, attrs)
        if tag in VOID:
            node.end = node.open_end
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = self._open(tag, attrs)
        node.end = node.open_end

    def handle_endtag(self, tag):
        pos = self._offset()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                for node in self.stack[i:]:
                    node.end = pos
                del self.stack[i:]
                return


def set_attrs(tag_text, changes):
    head = re.match(r"<[^\s/>]+", tag_text)
    out, pos, seen = [head.group(0)], head.end(), set()
    while (m := ATTR.match(tag_text, pos)):
        name = m.group(2).lower()
        if name in changes:
            out.append(f'{m.group(1)}{m.group(2)}="{escape(changes[name])}"')
            seen.add(name)
        else:
            out.append(m.group(0))
        pos = m.end()
    out += [f' {k}="{escape(v)}"' for k, v in changes.items() if k not in seen]
    out.append(tag_text[pos:])
    return "".join(out)


class English:
    def __init__(self, page):
        self.page = page
        self.src = (ROOT / page["src"]).read_text(encoding="utf-8")
        self.tree = Tree(self.src)
        self.paths = {p["ko"]: p["en"] for p in PAGES}
        self.meta = {**COMMON_META, **page["meta"], "og:url": url(page["en"])}
        self.meta_used = set()
        self.edits, self.warnings = [], []
        self.gallery = 0

    def text(self, node):
        return unescape(self.src[node.open_end:node.end]).strip()

    def inner(self, node, html):
        self.edits.append((node.open_end, node.end, html))

    def warn(self, msg):
        self.warnings.append(f"{self.page['src']}: {msg}")

    def build(self):
        for node in self.tree.nodes:
            self.translate(node)
        unused = set(self.meta) - self.meta_used
        if unused:
            self.warn("meta not found in source: " + ", ".join(sorted(unused)))
        edits = self.edits + [(n.start, n.open_end, set_attrs(self.src[n.start:n.open_end], n.changes))
                              for n in self.tree.nodes if n.changes]
        edits.sort(key=lambda e: (e[0], -e[1]))
        out, pos, covered = [], 0, -1
        for start, end, text in edits:
            if start < covered:
                if end <= covered:
                    continue
                raise ValueError(f"overlapping edits at {start}")
            out += [self.src[pos:start], text]
            pos = covered = end
        out.append(self.src[pos:])
        return "".join(out)

    def translate(self, n):
        a, cls = n.attrs, n.classes()
        if n.tag == "html":
            n.changes["lang"] = "en"
        if "data-en-html" in a and "data-ko-html" in a:
            self.inner(n, a["data-en-html"])
            # Entity-escaped markup inside the attributes keeps naive tag-stripping text extractors from misreading them.
            n.changes.update({"data-ko-html": a["data-ko-html"], "data-en-html": a["data-en-html"]})
        elif "data-en" in a and "data-ko" in a:
            self.inner(n, escape(a["data-en"], quote=False))
        if a.get("lang") == "ko" and ("data-en" in a or "data-en-html" in a):
            n.changes["lang"] = "en"
        if "data-label-en" in a and "data-label-ko" in a:
            n.changes["aria-label"] = a["data-label-en"]
        if "data-alt-en" in a and "data-alt-ko" in a:
            n.changes["alt"] = a["data-alt-en"]
        self.link_card(n, cls)
        self.mirror_js(n, a)
        self.links(n, a, cls)
        self.head(n, a)

    def link_card(self, n, cls):
        card = n.ancestor(lambda p: "link" in p.classes() and "data-title-en" in p.attrs)
        if card is None:
            return
        c = card.attrs
        if "link-title" in cls:
            self.inner(n, escape(c["data-title-en"], quote=False))
        elif "link-sub" in cls:
            self.inner(n, escape(c.get("data-desc-en", ""), quote=False))
        elif "link-tags" in cls:
            tags = [t for t in (c.get("data-tags-en") or "").split("|") if t]
            self.inner(n, "".join(f'<span class="link-tag">{escape(t, quote=False)}</span>' for t in tags))
        elif "link-when" in cls or "link-cta-label" in cls:
            ko_key, en_key = ("ko", "en") if "link-when" in cls else ("cta_ko", "cta_en")
            phases = json.loads(c.get("data-phases") or "[]")
            baked = self.text(n)
            match = next((p for p in phases if p.get(ko_key) == baked), None)
            if match is None:
                match = next((p for p in phases if p.get(en_key)), None)
                self.warn(f"no phase matches {baked!r}; using {match and match.get(en_key)!r}")
            if match and match.get(en_key):
                self.inner(n, escape(match[en_key], quote=False))
        elif "link-url" in cls:
            href = c.get("href", "")
            if href in self.paths:
                self.inner(n, escape(self.text(n).replace("bio.cmdspace.work" + href.rstrip("/"),
                                                          "bio.cmdspace.work" + self.paths[href]), quote=False))

    def mirror_js(self, n, a):
        """Text the page script writes on load, so the English HTML matches what a browser shows."""
        if "data-gallery-index" in a:
            self.gallery += 1
            n.changes["aria-label"] = f"Enlarge field photo {self.gallery}"
        if n.tag == "img" and n.parent is not None and "data-gallery-index" in n.parent.attrs:
            n.changes["alt"] = f"CMDSPACE field photo {self.gallery:02d}"
        ident = a.get("id")
        if ident == "nowStatus":
            m = re.fullmatch(r"(\d+)개 과정", self.text(n))
            if m:
                count = int(m.group(1))
                self.inner(n, f"{count} program" + ("" if count == 1 else "s"))
            else:
                self.warn(f"nowStatus text not recognized: {self.text(n)!r}")
        elif ident == "filterStatus":
            m = re.fullmatch(r"전체 (\d+)개 링크", self.text(n))
            if m:
                self.inner(n, f"All {m.group(1)} links")
            else:
                self.warn(f"filterStatus text not recognized: {self.text(n)!r}")
        elif ident == "langBtn":
            self.inner(n, "KO")
            n.changes["aria-label"] = "한국어로 전환"
        elif ident == "themeBtn" and a.get("aria-label") in THEME_LABEL_EN:
            n.changes["aria-label"] = THEME_LABEL_EN[a["aria-label"]]

    def links(self, n, a, cls):
        if n.tag != "a":
            return
        if "lang-link" in cls:
            n.changes.update({"href": self.page["ko"], "hreflang": "ko", "lang": "ko"})
            self.inner(n, "한국어")
            return
        path, _, frag = (a.get("href") or "").partition("#")
        if path in self.paths:
            n.changes["href"] = self.paths[path] + ("#" + frag if frag else "")

    def head(self, n, a):
        if n.tag == "title":
            self.inner(n, escape(self.page["title"], quote=False))
        elif n.tag == "meta":
            key = a.get("name") or a.get("property")
            if key in self.meta:
                n.changes["content"] = self.meta[key]
                self.meta_used.add(key)
        elif n.tag == "link" and a.get("rel") == "canonical":
            n.changes["href"] = url(self.page["en"])
        elif n.tag == "script" and a.get("type") == "application/ld+json":
            data = self.jsonld(json.loads(self.src[n.open_end:n.end]))
            line_start = self.src.rfind("\n", 0, n.start) + 1
            indent = self.src[line_start:n.start]
            body = json.dumps(data, ensure_ascii=False, indent=4).replace("</", "<\\/")
            self.inner(n, "\n" + "\n".join(indent + line for line in body.splitlines()) + "\n" + indent)

    def jsonld(self, node):
        if isinstance(node, list):
            return [self.jsonld(x) for x in node]
        if not isinstance(node, dict):
            return node
        node = {k: self.jsonld(v) for k, v in node.items()}
        if node.get("@type") == "Person" and node.get("@id") == PERSON_ID:
            node["name"] = PERSON_EN["name"]
            alt = node.get("alternateName")
            if isinstance(alt, list):
                node["alternateName"] = ["구요한" if x == "Yohan Koo" else x for x in alt]
            elif alt == "Yohan Koo":
                node["alternateName"] = "구요한"
            if "description" in node:
                node["description"] = PERSON_EN["description"]
            if "knowsAbout" in node:
                node["knowsAbout"] = [KNOWS_ABOUT_EN.get(x, x) for x in node["knowsAbout"]]
        ko_url, en_url = url(self.page["ko"]), url(self.page["en"])
        if node.get("@type") in ("WebPage", "ProfilePage") and node.get("url") == ko_url:
            node["url"] = en_url
            if str(node.get("@id", "")).startswith(ko_url):
                node["@id"] = en_url + node["@id"][len(ko_url):]
            node["inLanguage"] = "en"
            if "name" in node and "name" in self.page:
                node["name"] = self.page["name"]
            if "description" in node:
                node["description"] = self.page["meta"]["description"]
        return node


class BodyText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_body, self.skip, self.chunks = False, 0, []

    def handle_starttag(self, tag, attrs):
        self.in_body = self.in_body or tag == "body"
        self.skip += tag in ("script", "style")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style")

    def handle_data(self, data):
        if self.in_body and not self.skip and data.strip():
            self.chunks.append(data.strip())


def korean_left(html):
    parser = BodyText()
    parser.feed(html)

    def bare(chunk):
        for word in KOREAN_ALLOWED:
            chunk = chunk.replace(word, "")
        return chunk

    return sorted({c for c in parser.chunks if HANGUL.search(bare(c))})


def main(argv):
    check = "--check" in argv
    stale = []
    for page in PAGES:
        en = English(page)
        html = en.build()
        for w in en.warnings:
            print("warning:", w, file=sys.stderr)
        left = korean_left(html)
        if left:
            print(f"{page['out']}: Korean text left in body: " + " | ".join(left), file=sys.stderr)
        out = ROOT / page["out"]
        if check:
            if not out.exists() or out.read_text(encoding="utf-8") != html:
                stale.append(page["out"])
            continue
        out.parent.mkdir(exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print("wrote", out)
    if stale:
        print("stale (run python3 scripts/build-en.py):", ", ".join(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
