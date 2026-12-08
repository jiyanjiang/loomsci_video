# GitHub public release plan — loomsci_video

Status: **published**.

- Repository: https://github.com/jiyanjiang/loomsci_video
- HEAD: `5dda65f`
- Public tree: code + tests + docs + 13 core SVG assets
- Private tree: full 29-asset DB and review artifacts remain local.

## Recommendation

Publish **one repository**, not the whole production stack:

```text
loomsci-video
```

Publish:

- `src/loomsci_video/` — contracts, schema, SVG/matrix core, scene DSL,
  renderer, cache, QC, selfcheck;
- `tests/` — schema/scene/asset/offline tests;
- `docs/` — story, scene, SVG QA, motion, information design, offline testing;
- `examples/*.py` and `examples/README.md`;
- `.github/workflows/ci.yml`;
- `LICENSE`, `SECURITY.md`, `THIRD_PARTY.md`, `pyproject.toml`, `README.md`;
- `assets/public_core.yaml` allowlist;
- the curated core SVG set only.

Do **not** publish:

- `loomsci_studio`, `wechat`, `bob_loomsci`, `reading` — production services,
  internal prompts, state and channel logic;
- `assets/assets.sqlite`, `assets/renders/`, `assets/review/`;
- `assets/manifest.yaml` — replace with the public subset manifest;
- `.env`, API keys, TAA links, run logs, job IDs, private PDFs, paper figures;
- generated MP4/PNG/SVG outputs from `examples/` (already gitignored).

## Public SVG core

The default pack is the 13 assets in `assets/public_core.yaml`:

```text
tech.quantum_computer
quantum.circuit
tech.telescope
tech.laser
phys.atom
phys.wave
phys.orbit
phys.lattice
phys.molecule
bio.dna
chem.reaction
cs.graph
data.chart_frame
```

Optional showcase additions (not in the default export):

```text
tech.docking
tech.satellite
bio.synapse
chem.beaker
cs.tree
cs.cycle
```

Held back:

```text
tech.detector
tech.spacecraft
tech.microscope
bio.neuron
bio.cell
data.axes
data.distribution
phys.coil
phys.spring
phys.pendulum
```

Reasons: validated/Tier A review pending, generic chart duplication, or
production-only showcase value. The public set is deliberately finite.

## Export

```bash
cd loomsci_video

# default: 13 core assets
python tools/export_public_core.py --out dist/loomsci-video-core

# optional: add the six showcase assets
python tools/export_public_core.py --out dist/loomsci-video-core-showcase --showcase
```

The export writes an asset-only tree with a generated `assets/manifest.yaml` and
copies `LICENSE` / `THIRD_PARTY.md`. It never copies the private DB or renders.

Public-core smoke test has been run in a clean temporary tree:

```text
13 assets exported
13/13 assets QA pass
33 tests pass
offline selfcheck pass
```

## Release checklist

```text
[ ] run tests: python -m unittest discover -s tests -v
[ ] run offline selfcheck: loomsci_video selfcheck --offline
[ ] export core pack
[ ] verify no .env, API keys, /Users paths, TAA IDs, private PDFs
[ ] replace full assets/manifest.yaml with the generated public manifest
[x] public-mode test adjustments (counts and MOTIONS no longer assume private assets)
[ ] git init / commit / tag v0.1.0
[ ] create GitHub repo loomsci-video (Apache-2.0)
[ ] push main + tag
[ ] enable CI
```

## Licensing

- Code: Apache-2.0.
- Original SVG artwork: CC0-1.0 as stated in `THIRD_PARTY.md`.
- No paper figures, PDFs, generated videos, or production state.
- If a public asset is later promoted, add it to `assets/public_core.yaml` and
  re-export; do not publish the private manifest by accident.

## Why not publish all 29

The full DB contains validated Tier A assets, variants, production-specific
charts and experiments. Publishing them would expose unfinished work and make
the public package harder to maintain. The core pack is the reusable teaching
vocabulary; showcase assets remain opt-in.
