# -*- coding: utf-8 -*-
"""SVG asset validation."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

FORBIDDEN_TAGS = {"script", "image", "foreignobject", "iframe", "object", "embed"}
FORBIDDEN_ATTRS = {"href", "xlink:href", "src"}


def _tag(el: ET.Element) -> str:
    return (el.tag or "").split("}")[-1].lower()


def _ids(root: ET.Element) -> set[str]:
    return {str(el.attrib.get("id")) for el in root.iter() if el.attrib.get("id")}


def validate_svg(svg: str, required_parts: list[str] | None = None) -> list[str]:
    errors: list[str] = []
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        return [f"invalid XML: {exc}"]
    if _tag(root) != "svg":
        errors.append("root is not <svg>")
    if not root.attrib.get("viewBox"):
        errors.append("missing viewBox")
    if any(ch.isspace() for ch in str(root.attrib.get("viewBox", ""))) is False:
        errors.append("viewBox must have four numbers")
    for el in root.iter():
        tag = _tag(el)
        if tag in FORBIDDEN_TAGS:
            errors.append(f"forbidden tag: {tag}")
        for key, value in el.attrib.items():
            name = key.split("}")[-1].lower()
            if name in FORBIDDEN_ATTRS:
                errors.append(f"forbidden attribute: {name}")
            if name == "href" or (name == "href" and str(value).strip()):
                errors.append("external reference")
        if tag == "text":
            errors.append("asset must not contain text")
    ids = _ids(root)
    for part in required_parts or []:
        if part not in ids:
            errors.append(f"missing part id: {part}")
    return sorted(set(errors))


def validate_file(path: Path, required_parts: list[str] | None = None) -> list[str]:
    if not path.is_file():
        return [f"missing file: {path}"]
    if path.suffix.lower() != ".svg":
        return ["asset must be .svg"]
    return validate_svg(path.read_text(encoding="utf-8"), required_parts)
