# -*- coding: utf-8 -*-
"""Build and query the local SVG asset database."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import yaml

from .validate import validate_file

from ..paths import ASSETS, ROOT

MANIFEST = ASSETS / "manifest.yaml"
DB = ASSETS / "assets.sqlite"


SCHEMA = """
create table if not exists assets(
  asset_id text primary key,
  namespace text not null,
  category text not null,
  tier text not null,
  status text not null,
  file text not null,
  view_box text not null,
  sha256 text not null,
  license text,
  author text,
  caption text,
  aliases_json text default '[]',
  tags_json text default '[]'
);
create table if not exists parts(
  asset_id text not null,
  part_id text not null,
  role text,
  pivot_x real,
  pivot_y real,
  bbox_json text default '{}',
  z integer default 0,
  primary key(asset_id, part_id)
);
create table if not exists actions(
  asset_id text not null,
  action text not null,
  params_json text default '{}',
  duration_s real,
  loop integer default 1,
  primary key(asset_id, action)
);
create table if not exists variants(
  asset_id text not null,
  variant_id text not null,
  state text,
  metadata_json text default '{}',
  primary key(asset_id, variant_id)
);
create table if not exists renders(
  asset_id text not null,
  sha256 text not null,
  width integer not null,
  height integer not null,
  png_path text not null,
  primary key(asset_id, sha256, width, height)
);
create table if not exists usages(
  asset_id text not null,
  video_id text not null,
  shot_id text not null,
  role text,
  start_s real,
  end_s real
);
"""


def load_manifest(path: Path = MANIFEST) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def build_db(manifest_path: Path = MANIFEST, db_path: Path = DB,
             assets_root: Path | None = None) -> dict:
    manifest_path = Path(manifest_path)
    assets_root = Path(assets_root or manifest_path.parent)
    data = load_manifest(manifest_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA)
    errors: list[str] = []
    count = 0
    for item in data.get("assets") or []:
        aid = str(item.get("asset_id") or "").strip()
        file_rel = str(item.get("file") or "").strip()
        if not aid or not file_rel:
            errors.append(f"bad asset entry: {item}")
            continue
        path = assets_root / file_rel
        required = [str(p.get("id")) for p in (item.get("parts") or []) if p.get("id")]
        errs = validate_file(path, required)
        if item.get("status") not in {"draft", "validated", "approved", "deprecated"}:
            errs.append("bad status")
        if errs:
            errors.extend(f"{aid}: {e}" for e in errs)
            continue
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        conn.execute(
            "insert or replace into assets(asset_id, namespace, category, tier, status, file,"
            " view_box, sha256, license, author, caption, aliases_json, tags_json)"
            " values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                aid, str(item.get("namespace") or aid.split(".")[0]),
                str(item.get("category") or "concept"), str(item.get("tier") or "B"),
                str(item.get("status") or "draft"), file_rel,
                str(item.get("view_box") or ""), sha,
                str(item.get("license") or ""), str(item.get("author") or ""),
                str(item.get("caption") or ""),
                json.dumps(item.get("aliases") or [], ensure_ascii=False),
                json.dumps(item.get("tags") or [], ensure_ascii=False),
            ),
        )
        conn.execute("delete from parts where asset_id=?", (aid,))
        for part in item.get("parts") or []:
            pivot = part.get("pivot") or [0, 0]
            conn.execute(
                "insert or replace into parts(asset_id,part_id,role,pivot_x,pivot_y,bbox_json,z)"
                " values(?,?,?,?,?,?,?)",
                (aid, str(part.get("id")), str(part.get("role") or ""),
                 float(pivot[0]), float(pivot[1]),
                 json.dumps(part.get("bbox") or {}, ensure_ascii=False),
                 int(part.get("z") or 0)),
            )
        conn.execute("delete from actions where asset_id=?", (aid,))
        for action in item.get("actions") or []:
            conn.execute(
                "insert or replace into actions(asset_id,action,params_json,duration_s,loop)"
                " values(?,?,?,?,?)",
                (aid, str(action.get("name")), json.dumps(action.get("params") or {}),
                 float(action.get("duration_s") or 0), int(action.get("loop", 1))),
            )
        count += 1
    conn.commit()
    conn.close()
    return {"db": str(db_path), "assets": count, "errors": errors}


def connect(path: Path = DB) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def list_assets(path: Path = DB, status: str | None = None) -> list[dict]:
    conn = connect(path)
    try:
        sql = "select * from assets"
        args = ()
        if status:
            sql += " where status=?"
            args = (status,)
        sql += " order by asset_id"
        return [dict(r) for r in conn.execute(sql, args)]
    finally:
        conn.close()


def get_asset(asset_id: str, path: Path = DB) -> dict | None:
    conn = connect(path)
    try:
        row = conn.execute("select * from assets where asset_id=?", (asset_id,)).fetchone()
        if not row:
            return None
        out = dict(row)
        out["parts"] = [dict(r) for r in conn.execute(
            "select * from parts where asset_id=? order by z,part_id", (asset_id,))]
        out["actions"] = [dict(r) for r in conn.execute(
            "select * from actions where asset_id=? order by action", (asset_id,))]
        return out
    finally:
        conn.close()


def find_assets(query: str, path: Path = DB, limit: int = 20) -> list[dict]:
    q = str(query or "").strip().lower()
    rows = [a for a in list_assets(path, status="approved")
            if q in " ".join([a.get("asset_id", ""), a.get("caption", ""),
                              a.get("aliases_json", ""), a.get("tags_json", "")]).lower()]
    return rows[:limit]


def asset_path(asset: dict, root: Path | None = None) -> Path:
    return Path(root or ASSETS) / str(asset["file"])
