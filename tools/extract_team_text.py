#!/usr/bin/env python3
"""v3.3 ([C팀]) — 대외 기본 소스에서 내부 전용 문구를 걷어내는 도구.

index.html 안에서
  · data-team-only  요소의 안쪽 HTML(내부 작업실 문구·팀 이름·드라이브 계정·보관실 이름)
  · data-pub        요소의 안쪽 HTML(내부판 문구)  → 바깥에는 data-pub 의 대외판 문구만 남긴다
  · 위 요소의 title 속성(팀 이름·수석자문 표기)
을 뽑아 internal/team-plain.partial.json 에 담고, index.html 에서는 지운다.
남은 자리에는 data-tk="p3" / data-tk="t7" 열쇠만 두고, 내부 금고를 연 뒤 JS가 되돌려 넣는다.

사용: python3 tools/extract_team_text.py
"""
import json, os, re
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "index.html")
OUT_JSON = os.path.join(ROOT, "internal", "team-plain.partial.json")

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
TEAM_WORDS = ("총괄", "기획", "홍보", "디자인", "수석자문")


class Node:
    __slots__ = ("tag", "attrs", "start", "cstart", "cend", "end", "key")

    def __init__(self, tag, attrs, start):
        self.tag, self.attrs, self.start = tag, dict(attrs), start
        self.cstart = self.cend = self.end = None
        self.key = None


class Collector(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.line_starts = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self.line_starts.append(i + 1)
        self.stack, self.nodes = [], []

    def pos(self):
        line, col = self.getpos()
        return self.line_starts[line - 1] + col

    def tag_end(self, start):
        i, q = start, None
        while i < len(self.text):
            c = self.text[i]
            if q:
                if c == q:
                    q = None
            elif c in "\"'":
                q = c
            elif c == ">":
                return i
            i += 1
        return -1

    def handle_starttag(self, tag, attrs):
        start = self.pos()
        n = Node(tag, attrs, start)
        e = self.tag_end(start)
        n.end = e + 1
        if tag in VOID or self.text[start:e].rstrip().endswith("/"):
            n.cstart = n.cend = n.end
            self.nodes.append(n)
            return
        n.cstart = e + 1
        self.stack.append(n)
        self.nodes.append(n)

    def handle_startendtag(self, tag, attrs):
        n = Node(tag, attrs, self.pos())
        n.end = self.tag_end(n.start) + 1
        n.cstart = n.cend = n.end
        self.nodes.append(n)

    def handle_endtag(self, tag):
        for k in range(len(self.stack) - 1, -1, -1):
            if self.stack[k].tag == tag:
                n = self.stack[k]
                n.cend = self.pos()
                n.end = self.text.find(">", self.pos()) + 1
                del self.stack[k:]
                return


def strip_title(start_tag):
    return re.sub(r"""\s+title=(?:"[^"]*"|'[^']*')""", "", start_tag, count=1)


def main():
    html = open(SRC, encoding="utf-8").read()
    p = Collector(html)
    p.feed(html)

    def inside(node, outer):
        return outer.cstart <= node.start < (outer.cend or outer.end)

    team_nodes = [n for n in p.nodes if "data-team-only" in n.attrs]
    pub_nodes = [n for n in p.nodes if "data-pub" in n.attrs]
    team_outer = []
    for n in team_nodes:
        if any(inside(n, o) for o in team_outer):
            continue
        if any(inside(n, o) for o in pub_nodes):
            continue
        team_outer.append(n)

    vault = {"html": {}, "titles": {}}
    edits = []

    def rewrite_start(node, key):
        st = html[node.start:node.cstart]
        title = node.attrs.get("title")
        if title and any(w in title for w in TEAM_WORDS):
            vault["titles"][key] = title
            st = strip_title(st)
        i = st.rfind(">")
        edits.append((node.start, node.cstart, st[:i] + ' data-tk="' + key + '"' + st[i:]))

    tk = 1
    for n in team_outer:
        inner = html[n.cstart:n.cend]
        title = n.attrs.get("title")
        if not inner.strip() and not (title and any(w in title for w in TEAM_WORDS)):
            continue
        key = "t%d" % tk
        tk += 1
        vault["html"][key] = inner
        rewrite_start(n, key)
        edits.append((n.cstart, n.cend, ""))

    pk = 1
    for n in pub_nodes:
        if any(inside(n, o) for o in team_outer):
            continue
        key = "p%d" % pk
        pk += 1
        vault["html"][key] = html[n.cstart:n.cend]
        rewrite_start(n, key)
        edits.append((n.cstart, n.cend, n.attrs.get("data-pub", "")))

    edits.sort(key=lambda e: e[0], reverse=True)
    out = html
    last = len(html) + 1
    for s, e, rep in edits:
        if e > last:
            raise SystemExit("overlap at %d" % s)
        out = out[:s] + rep + out[e:]
        last = s

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(vault, f, ensure_ascii=False, indent=1)
    open(SRC, "w", encoding="utf-8").write(out)
    print("html keys: %d  title keys: %d  edits: %d" % (len(vault["html"]), len(vault["titles"]), len(edits)))


if __name__ == "__main__":
    main()
