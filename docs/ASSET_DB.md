# SVG asset DB contract

## Storage

Runtime SQLite database built from `assets/manifest.yaml`.

```text
assets
parts
actions
variants
renders
usages
```

## Asset fields

```text
asset_id, namespace, category, tier, status,
view_box, sha256, license, author, caption,
aliases, concept_tags
```

## Status

```text
draft -> validated -> approved -> deprecated
```

Only `approved` assets may enter a public render.

## Seed assets for V1

```text
tech.quantum_computer
phys.orbit
phys.wave
phys.atom
data.axes
```

Then expand to 15 assets after the vertical slice.

## Quantum computer

2.5D isometric SVG. Parts:

```text
cryostat_top, plate_1, plate_2, plate_3, chip, wiring, shield
```

Actions:

```text
assemble, cool, pulse, descend, rotate
```
