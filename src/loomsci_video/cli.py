# -*- coding: utf-8 -*-
"""CLI for LoomSci Video."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__, paths, selfcheck
from .assets import db, qa
from .ids import run_id, video_id
from .lexicon import match_assets
from .source import arxiv
from .story import planner, scene as scene_builder
from .story.schema import from_dict
from . import video


def _assets_build(args) -> int:
    result = db.build_db()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result["errors"] else 1


def _assets_list(args) -> int:
    rows = db.list_assets(status=args.status)
    for row in rows:
        print(f"{row['asset_id']:<28} {row['status']:<10} {row['tier']:<2} {row['caption']}")
    return 0


def _assets_validate(args) -> int:
    result = db.build_db()
    if result["errors"]:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    print(f"assets ok: {result['assets']}")
    return 0


def _assets_qa(args) -> int:
    db.build_db()
    rows = []
    for asset in db.list_assets():
        meta = db.get_asset(asset["asset_id"]) or {}
        parts = [p["part_id"] for p in meta.get("parts") or []]
        result = qa.check(paths.ASSETS / asset["file"], parts, asset["tier"])
        rows.append({"asset_id": asset["asset_id"], **result})
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["pass"] for r in rows) else 1


def _selfcheck(args) -> int:
    result = selfcheck.run()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


def _story(args) -> int:
    if args.lang != "en":
        raise SystemExit("V1 supports English only (--lang en)")
    source = arxiv.fetch(args.arxiv)
    assets = db.list_assets(status="approved")
    selected = match_assets(" ".join([source["title"], source["abstract"]]), assets, limit=6)
    if not selected:
        selected = assets[:4]
    result = planner.plan(source, assets, use_llm=not args.no_llm)
    story, check = result
    out = Path(args.out).expanduser() if args.out else (
        Path.home() / ".loom" / "runs" / run_id())
    out.mkdir(parents=True, exist_ok=True)
    vid = video_id(source["source_id"], args.lang, "story-v1", "scene-v1")
    payload = story.to_dict()
    payload["video_id"] = vid
    payload["check"] = check
    payload["selected_assets"] = [a["asset_id"] for a in selected]
    payload["source"] = {k: source.get(k) for k in
                         ("source_id", "arxiv_id", "title", "url", "categories")}
    (out / f"{vid}_story.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"video_id": vid, "out": str(out),
                      "check": check}, ensure_ascii=False, indent=2))
    return 0 if check["pass"] else 1


def _make(args) -> int:
    out = Path(args.out).expanduser()
    assets = db.list_assets(status="approved")
    if args.arxiv:
        source = arxiv.fetch(args.arxiv)
        story_obj, check = planner.plan(source, assets, use_llm=not args.no_llm)
        story = story_obj.to_dict()
        story["video_id"] = video_id(source["source_id"], "en", "story-v1", "scene-v1")
        story["check"] = check
        story["source"] = {k: source.get(k) for k in
                           ("source_id", "arxiv_id", "title", "url", "categories")}
    else:
        path = Path(args.story).expanduser()
        story = json.loads(path.read_text(encoding="utf-8"))
    compiled, mode = scene_builder.plan(from_dict(story), assets, use_llm=not args.no_llm)
    root = paths.ROOT
    vid = story.get("video_id") or video.ids.video_id(
        str((story.get("source") or {}).get("source_id") or "source"), "en", "story-v1")
    story["video_id"] = vid
    if args.storyboard_only:
        board = video.storyboard(compiled, root=root, out=out,
                                 story_title=story.get("title") or "", video_id=vid)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{vid}_scene.json").write_text(
            json.dumps({k: v for k, v in compiled.items() if not k.startswith("_")},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out / f"{vid}_story.json").write_text(
            json.dumps(story, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        payload = {"video_id": vid, "storyboard": board, "scene_mode": mode}
        if compiled.get("_scene_error"):
            payload["scene_error"] = compiled["_scene_error"]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    result = video.render(story, compiled, root=root, out=out,
                          video_id=vid, force=args.force)
    result["scene_mode"] = mode
    if compiled.get("_scene_error"):
        result["scene_error"] = compiled["_scene_error"]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["qc"]["pass"] else 1

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="loomsci_video")
    ap.add_argument("--version", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("assets-build")
    p.set_defaults(func=_assets_build)
    p = sub.add_parser("assets-list")
    p.add_argument("--status", default=None)
    p.set_defaults(func=_assets_list)
    p = sub.add_parser("assets-validate")
    p.set_defaults(func=_assets_validate)
    p = sub.add_parser("assets-qa")
    p.set_defaults(func=_assets_qa)
    p = sub.add_parser("selfcheck")
    p.add_argument("--offline", action="store_true")
    p.set_defaults(func=_selfcheck)
    p = sub.add_parser("story")
    p.add_argument("--arxiv", required=True)
    p.add_argument("--lang", default="en", choices=["en"])
    p.add_argument("--out", default=None)
    p.add_argument("--no-llm", action="store_true")
    p.set_defaults(func=_story)
    p = sub.add_parser("make")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--story")
    src.add_argument("--arxiv")
    p.add_argument("--out", required=True)
    p.add_argument("--no-llm", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--storyboard-only", action="store_true")
    p.set_defaults(func=_make)
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.version:
        print(__version__)
        return 0
    if getattr(args, "func", None):
        return int(args.func(args))
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
