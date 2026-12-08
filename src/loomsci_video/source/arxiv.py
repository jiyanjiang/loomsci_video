# -*- coding: utf-8 -*-
"""arXiv source adapter (metadata + abstract only)."""
from __future__ import annotations

import re
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

API = "https://export.arxiv.org/api/query?id_list={ids}&max_results={n}"
NEW = "https://arxiv.org/list/{category}/new"
UA = "LoomSciVideo/0.1 (mailto:loomsci@example.com)"


def arxiv_id(value: str) -> str:
    text = (value or "").strip()
    m = re.search(r"arXiv[\s:]*([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", text, re.I)
    if m:
        return m.group(1)
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", text, re.I)
    if m:
        return m.group(1)
    if re.fullmatch(r"[0-9]{4}\.[0-9]{4,5}(?:v\d+)?", text):
        return text
    raise ValueError(f"not an arXiv ID: {value!r}")


def _get(url: str, timeout: int = 40) -> str:
    import time
    last = None
    for attempt in range(3):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    raise last  # type: ignore[misc]


def fetch_new_ids(category: str = "quant-ph", limit: int = 30) -> list[str]:
    page = _get(NEW.format(category=category))
    ids = re.findall(r"arXiv:([0-9]{4}\.[0-9]{4,5})", page)
    out = []
    for aid in ids:
        if aid not in out:
            out.append(aid)
        if len(out) >= limit:
            break
    return out


def fetch(identifier: str) -> dict:
    aid = arxiv_id(identifier)
    raw = _get(API.format(ids=aid, n=1))
    root = ET.fromstring(raw)
    ns = {"a": "http://www.w3.org/2005/Atom",
          "arxiv": "http://arxiv.org/schemas/atom"}
    entry = root.find("a:entry", ns)
    if entry is None:
        raise RuntimeError(f"arXiv entry not found: {aid}")
    title = " ".join((entry.findtext("a:title", default="", namespaces=ns) or "").split())
    abstract = " ".join((entry.findtext("a:summary", default="", namespaces=ns) or "").split())
    authors = [(" ".join((a.findtext("a:name", default="", namespaces=ns) or "").split()))
               for a in entry.findall("a:author", ns)]
    categories = [c.attrib.get("term", "") for c in entry.findall("a:category", ns)
                  if c.attrib.get("term")]
    primary = entry.find("arxiv:primary_category", ns)
    published = entry.findtext("a:published", default="", namespaces=ns) or ""
    return {
        "source_id": f"arXiv:{aid}",
        "source_type": "arxiv",
        "arxiv_id": aid,
        "url": f"https://arxiv.org/abs/{aid}",
        "pdf_url": f"https://arxiv.org/pdf/{aid}",
        "title": unescape(title),
        "abstract": unescape(abstract),
        "body": unescape(abstract),
        "authors": [a for a in authors if a],
        "categories": categories,
        "primary_category": primary.attrib.get("term", "") if primary is not None else "",
        "published_at": published,
    }
