#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按内容长度给 Markdown 管道表格设置相对列宽（Pandoc 用分隔行横线数量判断列宽）。"""
from __future__ import annotations

import math
import re
import sys
import unicodedata
from pathlib import Path

SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")


def display_len(text: str) -> int:
    n = 0
    for ch in text.strip():
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            n += 2
        else:
            n += 1
    return n


def cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def align_marker(orig: str) -> tuple[str, str]:
    orig = orig.strip()
    left = ":" if orig.startswith(":") else ""
    right = ":" if orig.endswith(":") else ""
    return left, right


def normalize(text: str) -> str:
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if (i + 1 < len(lines) and "|" in line and SEP_RE.match(lines[i + 1])):
            header = cells(line)
            sep = cells(lines[i + 1])
            rows = [header]
            j = i + 2
            while j < len(lines) and lines[j].strip() and "|" in lines[j]:
                rows.append(cells(lines[j]))
                j += 1
            ncol = len(header)
            if all(len(r) == ncol for r in rows) and len(sep) == ncol:
                maxlens = [0] * ncol
                for r in rows:
                    for k, v in enumerate(r):
                        maxlens[k] = max(maxlens[k], display_len(v))
                # 使用 0.6 次方压缩极端长度，保证数字列不至于过窄
                weights = [max(2.0, (max(4, x)) ** 0.6) for x in maxlens]
                total = sum(weights)
                dashes = [max(8, round(w / total * 104)) for w in weights]
                new_sep = []
                for orig, d in zip(sep, dashes):
                    l, r = align_marker(orig)
                    fill = "-" * max(8, d)
                    new_sep.append(f"{l}{fill}{r}")
                out.append(line)
                out.append("| " + " | ".join(new_sep) + " |")
                out.extend(lines[i + 2:j])
                i = j
                continue
        out.append(line)
        i += 1
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def main() -> None:
    for arg in sys.argv[1:]:
        p = Path(arg)
        original = p.read_text(encoding="utf-8")
        updated = normalize(original)
        if updated != original:
            p.write_text(updated, encoding="utf-8")
            print("normalized", p)
        else:
            print("unchanged", p)


if __name__ == "__main__":
    main()
