"""Obsidian block references for a single Books + MindMaps export."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


def _keys(note, part, value):
    # Only exact content matches. An image is compared by its exported bytes.
    digest = hashlib.sha256(value if isinstance(value, bytes) else value.encode()).digest()
    book = note["ZBOOKMD5"]
    yield book, note["ZNOTEID"], part, digest
    page, pos = note["ZSTARTPAGE"], note["ZSTARTPOS"]
    excerpt = note["ZHIGHLIGHT_TEXT"]
    if book and page and pos and excerpt and excerpt.strip():
        yield book, page, pos, excerpt, part, digest


@dataclass
class BlockIndex:
    targets: dict = field(default_factory=dict)
    embedded: int = 0

    def lookup(self, note, part, value):
        for key in _keys(note, part, value):
            target = self.targets.get(key)
            if target:
                self.embedded += 1
                return target
        return None


@dataclass
class BookBlocks:
    # Publish only after the book has actually been written.
    path: str
    targets: dict = field(default_factory=dict)
    used: set = field(default_factory=set)

    def anchor(self, note, part, value, lines, backlink):
        nid = note["ZNOTEID"]
        block = "mn-" + hashlib.sha256(nid.encode()).hexdigest()[:16]
        if part != "excerpt":
            block += "-" + part
        if block in self.used:
            return
        self.used.add(block)
        if part == "image":
            # The image and its optional backlink form one ordinary paragraph.
            lines[-2] += " ^" + block
        else:
            # Blockquotes and callouts need a free-standing block identifier.
            lines.extend(["^" + block, ""])
        target = (f"![[{self.path}#^{block}]]", nid if backlink else None)
        for key in _keys(note, part, value):
            self.targets.setdefault(key, target)
