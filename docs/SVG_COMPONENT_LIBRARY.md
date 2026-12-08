# SVG component library

`loomsci_video` is the canonical SVG component library. It is consumed by:

```text
loomsci_video renderer
auto_science (production default)
Bob executor (default video route)
WeCom bridge (auto_science and explicit loomsci_video engines)
```

The library is a **growing catalog**, not a fixed enum in code.

## Discovery

Consumers resolve the library root in this order:

```text
LOOMSCI_VIDEO_HOME
  -> sibling loomsci_video checkout when unset
```

Bob sets `LOOMSCI_VIDEO_HOME` before spawning `auto_science`; the WeCom
`VideoService` sets it for both `auto_science` and `loomsci_video`. The
`auto_science` SVG adapter is `video/pipeline/svg_library.py`.

Only assets with:

```yaml
status: approved
```

are eligible for production selection. Draft/validated assets stay visible in
the private asset DB for human review but cannot enter a video.

## Adding a component

No Python change is required. Add the art and its manifest metadata:

```text
assets/svg/<namespace>.<name>.svg
assets/manifest.yaml
```

Example manifest entry:

```yaml
- asset_id: tech.example
  namespace: tech
  category: instrument
  tier: B
  status: draft
  file: svg/tech.example.svg
  view_box: 0 0 1600 1200
  license: CC0-1.0
  author: LoomSci
  caption: short English description
  aliases:
    - example instrument
    - example probe
  aliases_zh:
    - 示例仪器
    - 示例探头
  tags:
    - example
    - instrument
  parts: []
  actions: []
```

Rules:

```text
SVG contains geometry only; no labels, titles, units or callouts
text is added by the video/annotation layer
view_box must be explicit
aliases and aliases_zh are the search vocabulary
parts are optional; add them when real part-level motion exists
no decorative rotation is implied by a component
```

Then:

```bash
python -m loomsci_video.cli assets-build
python -m loomsci_video.cli assets-validate
python -m loomsci_video.cli assets-qa
```

Review the rendered frame at 320 px and move the status:

```text
draft -> validated -> approved
```

`approved` is the production gate. Public export remains a separate curated
allowlist (`assets/public_core.yaml`); the private library may grow without
shipping every asset publicly.

## Runtime selection

`auto_science` calls `select_component(card, cue)` for a gap. The selector:

1. loads `approved` assets from the manifest;
2. scores `aliases`, `aliases_zh`, tags, caption tokens and asset-id tokens;
3. requires a minimum confidence;
4. falls back to the existing deterministic static diagram when no component
   matches.

The manifest is cached by `mtime_ns`, so adding an approved asset invalidates
the catalog on the next selection in a long-lived process. Each auto_science
job is also a fresh subprocess.

One good component is better than a collage. The normal target is 1–2 reusable
SVG components per video. `static_diagram` enforces a distinct-component budget
(`LOOMSCI_SVG_COMPONENT_LIMIT`, default 2) so a matching illustration is not
repeated in every cue; temporary deterministic diagrams remain the fallback.

## Why this stays maintainable

- New components are data, not branches in the renderer.
- Aliases are the only search contract; add Chinese and English vocabulary.
- `approved` gates production; `validated` remains review-only.
- Public core and private accumulation are separate.
- Components carry no text, so annotation/language changes do not require
  redrawing art.
