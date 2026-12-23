"""按书源目录匹配笔记位置。CLI 直接调用，Obsidian 插件内嵌同一份代码。"""
from __future__ import annotations

import bisect
import json
import math
import posixpath
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from urllib.parse import unquote, urldefrag
from xml.etree import ElementTree as ET


# PDFKit 的目标页从 0 开始，MarginNote 的 ZSTARTPAGE 从 1 开始。
# PDF 坐标原点在左下角，取负值后可以按阅读顺序比较。
_PDF_OUTLINE = r"""
ObjC.import("PDFKit")
function run(argv) {
    const doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
    const result = [];
    function walk(node, depth) {
        if (node.isNil() || depth > 64) return;
        for (let i = 0; i < node.numberOfChildren; i++) {
            const child = node.childAtIndex(i);
            try {
                const dest = child.destination;
                const page = Number(doc.indexForPage(dest.page)) + 1;
                if (page > 0 && page <= Number(doc.pageCount)) {
                    result.push([page, dest.point.y, depth, ObjC.unwrap(child.label)]);
                }
            } catch (_) { /* 目录也可能包含外部链接或没有目标的分组。 */ }
            walk(child, depth + 1);
        }
    }
    if (!doc.isNil()) walk(doc.outlineRoot, 1);
    return JSON.stringify(result);
}
"""


def _pdf_outline(path):
    result = subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-e", _PDF_OUTLINE, path],
        capture_output=True, timeout=15, check=True,
    )
    return [(p, _y(y), depth, label) for p, y, depth, label in json.loads(result.stdout)]


def _epub_locations(root):
    """将 EPUB 目录锚点和 MarginNote 的 /html/body/... 路径映射到同一阅读顺序。"""
    anchors, paths = {}, {}

    def visit(element, prefix):
        rank = len(paths) + 1
        paths[prefix] = rank
        for attr in ("id", "name", "{http://www.w3.org/XML/1998/namespace}id"):
            if element.get(attr):
                anchors[element.get(attr)] = rank
        counts = Counter()
        for child in element:
            tag = child.tag.split("}")[-1].lower()
            counts[tag] += 1
            index = f"[{counts[tag]}]" if counts[tag] > 1 else ""
            visit(child, f"{prefix}/{tag}{index}")

    visit(root, "/html")
    return anchors, paths


def _epub_outline(path, locations):
    """EPUB 3 导航或 EPUB 2 NCX，按 spine 顺序定位到内容文件。"""
    with zipfile.ZipFile(path) as z:
        def read(name):
            if z.getinfo(name).file_size > 8_000_000:
                raise ValueError("oversized EPUB navigation file")
            return ET.fromstring(z.read(name))

        def resolve(base, href):
            return posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(urldefrag(href)[0])))

        opf = read("META-INF/container.xml").find(".//{*}rootfile").attrib["full-path"]
        package = read(opf)
        items = {e.get("id"): e for e in package.findall(".//{*}item")}
        spine = package.find("{*}spine")
        pages = {resolve(opf, items[e.get("idref")].get("href")): i
                 for i, e in enumerate(spine.findall("{*}itemref"), 1)}
        for item in items.values():
            nav = "nav" in item.get("properties", "").split()
            if not nav and item.get("media-type") != "application/x-dtbncx+xml":
                continue
            base = resolve(opf, item.get("href"))
            root = read(base)
            if nav:
                toc = next((n for n in root.iterfind(".//{*}nav")
                            if "toc" in n.get("{http://www.idpf.org/2007/ops}type", "").split()
                            or n.get("role") == "doc-toc"), None)
            else:
                toc = root.find("{*}navMap")
            if toc is None:
                continue
            result = []

            def walk(parent, depth):
                for entry in parent.findall("{*}ol/{*}li" if nav else "{*}navPoint"):
                    label = entry.find("{*}a" if nav else "{*}navLabel")
                    link = label if nav else entry.find("{*}content")
                    if label is not None and link is not None:
                        href = link.get("href" if nav else "src", "")
                        name = resolve(base, href)
                        if name in pages:
                            fragment = unquote(urldefrag(href)[1])
                            result.append((name, fragment, depth, "".join(label.itertext())))
                    walk(entry, depth + 1)

            walk(toc, 1)
            if result:
                counts = Counter(row[0] for row in result)
                anchors = {}
                entries = []
                for name, fragment, depth, label in result:
                    page = pages[name]
                    if counts[name] > 1 and name not in anchors:
                        try:
                            anchors[name], locations[page] = _epub_locations(read(name))
                        except (KeyError, ET.ParseError, ValueError, RecursionError):
                            anchors[name] = {}
                    rank = anchors.get(name, {}).get(fragment, 0)
                    if not rank and entries and entries[-1][0] == page:
                        continue
                    entries.append((page, rank, depth, label))
                return entries
    return []


def _y(value):
    try:
        y = float(value)
        return -y if 0 < y < 1e6 else -math.inf
    except (TypeError, ValueError):
        return -math.inf


def _position(pos, paths):
    if (pos or "").startswith("/"):
        xpath, _, offset = pos.partition("|")
        # MarginNote 的 EPUB 阅读器可能额外套两层 div。
        xpath = xpath.replace("[1]", "")
        if xpath not in paths and xpath.startswith("/html/body/div/div/"):
            xpath = xpath.replace("/html/body/div/div/", "/html/body/", 1)
        rank = paths.get(xpath, 0)
        start = offset.split("|")[0]
        return rank, int(start) if start.isdecimal() else 0
    x, _, y = (pos or "").partition(",")
    try:
        return _y(y), float(x)
    except ValueError:
        return -math.inf, 0


def _outline(path, fallback, locations):
    entries = []
    try:
        if path and path.lower().endswith(".pdf"):
            entries = _pdf_outline(path)
        elif path and path.lower().endswith(".epub"):
            entries = _epub_outline(path, locations)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, AttributeError,
            TypeError, ET.ParseError, zipfile.BadZipFile, RuntimeError):
        pass
    if not entries:
        # MarginNote 的目录节点常缺失层级；同页无坐标时用首个标题。
        entries = [(page, _y((pos or "").partition(",")[2]), 1, title)
                   for page, pos, title in fallback]
    # 部分扫描版把每一页做成 x-1、x-2 或纯页码书签，并非章节。
    if len(entries) >= 3 and all(
        re.fullmatch(r"(?:x-)?0*" + str(page), (label or "").strip(), re.I) and level == 1
        for page, _, level, label in entries
    ):
        return {}
    points = {}
    for page, order, level, title in entries:
        title = " ".join((title or "").split())
        if not title or not page or page < 1:
            continue
        key = (page, order)
        if key not in points or level > points[key][0]:
            points[key] = (level, title)
    return points


def chapter_groups(sources, markers, notes):
    """返回按原书顺序排列的 [Markdown 层级, 标题, 笔记 ID 列表]，不补父级。"""
    groups = []
    for book, path in sources.items():
        selected = [(page, pos, nid) for key, page, pos, nid in notes
                    if key == book and page and page > 0]
        if not selected:
            continue
        locations = {}
        points = _outline(path, markers.get(book, []), locations)
        if not points:
            continue
        keys = sorted(points)
        buckets = defaultdict(list)
        positions = [(page, *_position(pos, locations.get(page, {})), nid)
                     for page, pos, nid in selected]
        for page, order, _, nid in sorted(positions):
            # 无纵坐标的笔记优先选本页第一个目录项。
            idx = bisect.bisect_right(keys, (page, order)) - 1
            if order in (-math.inf, 0):
                first = bisect.bisect_left(keys, (page, -math.inf))
                if first < len(keys) and keys[first][0] == page:
                    idx = first
            if idx >= 0:
                buckets[idx].append(nid)
        for idx in sorted(buckets):
            level, title = points[keys[idx]]
            groups.append((min(level + 1, 6), title, buckets[idx]))
    return groups


if __name__ == "__main__":
    print(json.dumps(chapter_groups(**json.load(sys.stdin)), ensure_ascii=False))
