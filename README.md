# LoomSci One Minute Video

`loomsci_video` turns an arXiv paper into a one-minute English scientific
explainer built from procedural SVG animation.

**V1:** `arXiv:ID -> ~60s English video`.

It is not a slide-deck generator, a PDF-page reader, or a stock-footage tool.
It does not generate raster images. Visuals are approved SVG assets composed
with affine transforms and keyframes.

Status: M5 release candidate. Not yet published.

```text
M0 contracts: done
M1 SVG/matrix core: done
M2 asset DB + 5 assets + 22s slice: done
M3 arXiv + English story planner: done
M4 60s render + QC baseline: done
M4.5 creative scene DSL: done
M4.6 storyboard review + per-shot cache: done
M4.7 part-level assembly motion: quantum computer integrated
M4.8 creative scene plan + plain-English narration gate: done
M4.9 chart semantics + visual question/stat layer: done
M5.0 60.7s creative E2E, preferred duration, QC pass: done
M5.1 SVG batch 2: spacecraft, microscope, coil, spring, pendulum, DNA, beaker, tree
M5.2 docking + spring stretch + 9-shot motion demo, 42.1s QC pass
M5.3 data-bound chart layer + satellite/synapse/reaction/chart-frame SVG batch
Public core pack: 13 approved assets; private DB retains the remaining 16 assets
M5 offline selfcheck + packaging: in progress
```

## GitHub release

See `docs/GITHUB_RELEASE.md`. The public repo is code + a curated core pack; the full asset DB is not published.

## Public core pack

The public GitHub release is intentionally a **finite curated pack**, not the full private asset DB.

```bash
python tools/export_public_core.py --out dist/loomsci-video-core
# 13 core assets by default
python tools/export_public_core.py --out dist/loomsci-video-core-showcase --showcase
# optional showcase additions
```

`assets/public_core.yaml` is the allowlist. Assets not listed there are not exported.

## Requirements

- Python 3.11+
- `ffmpeg` for video rendering
- Chrome/Chromium for the first SVG asset rasterization
- `edge-tts` for the default English voice (or a compatible replacement)
- An OpenAI-compatible LLM endpoint for story/scene planning

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

## Offline check

No API key, network, TTS, or video render:

```bash
loomsci_video selfcheck --offline
```

Unit tests:

```bash
python -m unittest discover -s tests -v
```

## Make a video

```bash
export DEEPSEEK_API_KEY=...
export DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

loomsci_video make --arxiv 2612.06325 --out ./out
```

Preview storyboard before rendering:

```bash
loomsci_video make --arxiv 2612.06325 --out ./out --storyboard-only
```

Re-render changed shots only:

```bash
loomsci_video make --story ./out/<video_id>_story.json --out ./out
```

Force a full re-render:

```bash
loomsci_video make --story ./out/<video_id>_story.json --out ./out --force
```

Layout-only fallback (no LLM scene planning):

```bash
loomsci_video make --arxiv 2612.06325 --out ./out --no-llm
```

## Output

```text
<video_id>_video.mp4
<video_id>_subtitles.srt
<video_id>_story.json
<video_id>_scene.json
<video_id>_storyboard.png
<video_id>_qc.json
```

`video_id` is stable:

```text
lsc-arxiv-<id>-<lang>-<content_hash>
```

## Data-bound charts

A shot may carry the same chart shape used by the production `chart_cards` line:

```json
{"kind":"bar","categories":["QAOA","four-symbol"],
 "series":[{"name":"cut fraction","values":[0.75,0.7578125],"unit":"cut fraction"}],
 "max":0.8,"title":"Radius one: cut fraction"}
```

`data.chart_frame` supplies only axes/grid; labels, values and units are drawn by the video layer. `$...$` math is rendered with Matplotlib mathtext.

## Assets

The first asset pack lives in `assets/svg/` and is indexed by
`assets/manifest.yaml`.

```bash
loomsci_video assets-validate
loomsci_video assets-list
```

`tech.quantum_computer` is the 2.5D showcase asset.

SVG quality bar: `docs/SVG_QA.md`; motion bar: `docs/MOTION_SPEC.md`; component library and growth: `docs/SVG_COMPONENT_LIBRARY.md`; asset backlog: `concepts/asset_backlog.yaml`.

## Design constraints

- English only in V1.
- 7 shots are typical; 6 allowed when one role is redundant.
- Target mean 60s; preferred 40–120s; longer work is reviewed, not truncated.
- Story hook is judged structurally, not by a phrase blacklist.
- The LLM writes story and scene JSON; it does not execute code.
- SVG assets are approved before use; no external references.
- Zero raster image generation.

## Optional lexicon

`concepts/asset_demand.json` is generated from the optional
`loomsci_lexicon` source (MIT). It is an asset-priority
inventory, not a prompt.

## License

Apache-2.0. See `LICENSE` and `THIRD_PARTY.md`.
