# -*- coding: utf-8 -*-
"""只读保护：识别 X1 定义 Word 中 Aster 亲手加页的第一手定义。

WPS 会把连续文字拆成多个 w:r/w:t，所以必须按可见文本拼接后再检查，不能
在带标签的原始 XML 上搜索。本模块只用标准库；读取失败时保守拒绝覆盖。
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ASTER_ADDENDUM_MARKER = "定义有头模式基本库：astdio.xh"
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_TEXT_RUN_TAG = f"{{{_W}}}t"


class DocumentGuardError(RuntimeError):
    """无法确认现有文档是否含 Aster 增补时抛出，调用方不得继续覆盖。"""


def visible_document_text(path: str | Path) -> str:
    """返回 word/document.xml 中所有 w:t 的拼接文本；不修改文件。"""
    try:
        with zipfile.ZipFile(Path(path)) as z:
            root = ET.fromstring(z.read("word/document.xml"))
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        raise DocumentGuardError(
            "拒绝覆盖：无法读取现有 Word 来确认是否含有 Aster 手工增补；"
            "请先关闭占用它的 WPS 窗口或修正读取问题，绝不盲写。"
        ) from exc
    return "".join(node.text or "" for node in root.iter() if node.tag == _TEXT_RUN_TAG)


def has_aster_addendum(path: str | Path) -> bool:
    """文件不存在返回 False；存在但读取失败则抛 DocumentGuardError。"""
    target = Path(path)
    if not target.exists():
        return False
    return ASTER_ADDENDUM_MARKER in visible_document_text(target)
