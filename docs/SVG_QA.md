# SVG QA standard

This standard applies to every approved SVG asset in `assets/svg/`.

## Tiers

| Tier | Use | Minimum structure | Approval |
|---|---|---|---|
| A | Hero scientific instruments / 3D-like objects | 3 addressable parts, pivots, 2 actions | 2 reviewers, score ≥ 4.5 |
| B | Concepts, mechanisms, data graphics | 1 part, 1 action or explicit static reason | 1 reviewer, score ≥ 4.0 |
| C | Icons, ambient objects | 1 part | 1 reviewer, score ≥ 3.5 |

Only `approved` assets may render.

## Gates

### G0 — safety and format

- valid XML, root `<svg>`, explicit `viewBox`;
- transparent background;
- no `<script>`, `<image>`, `<foreignObject>`, `<iframe>`, external `href`;
- no text baked into the asset;
- no external fonts, URLs or network references;
- file is SVG and hash is recorded.

### G1 — structure

- all declared `parts` exist as addressable `<g id="...">`;
- pivots sit inside the part's logical bounds;
- z-order is explicit;
- Tier A has at least three independently movable parts;
- declared actions have a pivot and a plausible motion range.

### G2 — recognition

A viewer who knows the object should recognize it at 320 px without labels.

- correct major components;
- correct topology / relative placement;
- plausible proportions;
- semantic color and material cues;
- no fake features that change the scientific meaning.

For a 2.5D instrument, the target is:

```text
recognizable + structurally faithful + deliberate 2.5D craft
```

not photorealistic.

### G3 — visual craft

- clear silhouette at 320 px and 800 px;
- no clipped strokes at the viewBox boundary;
- consistent palette and stroke language;
- at least three shade levels for Tier A (base / shadow / highlight);
- gradients support depth, not decoration;
- safe margins; no accidental overlap that hides a part.

### G4 — motion readiness

- at least one meaningful action or keyframed transform;
- motion reveals a relationship, not decoration;
- no action that breaks the pivot or sends a part outside the frame;
- three beats are possible without a static frame.

## Human score

```text
5  instantly recognizable, publicly showcaseable
4  recognizable, minor simplification
3  generic/ambiguous but usable as a draft
2  wrong or misleading
1  unusable
```

Public hero assets require 5.  
Tier A approval requires ≥4.5 and two reviewers.  
Tier B approval requires ≥4.0.  
Tier C approval requires ≥3.5.

## Reference images and similarity

Real images are useful as **design references**, not as tracing or pixel targets.

For Tier A/B assets:

1. Find 1–3 authoritative references (official lab page, NASA/ESA, museum,
   manufacturer, public-domain photograph, paper schematic).
2. Record only the reference URL, license, and a feature checklist; do not
   commit copyrighted images to the public repository.
3. Check the feature list manually.

Example for `tech.quantum_computer`:

```text
- dilution refrigerator plates
- central quantum chip
- wiring / microwave lines
- shield / enclosure
- 3/4 isometric depth
- cold cyan + warm gold material cues
```

Similarity metrics:

- **Do not use SSIM/pixel similarity as a gate.** Stylized SVG and photographs
  are different media.
- CLIP/DINO/VLM semantic similarity may be used as an advisory warning, not an
  approval gate.
- The authoritative signal is a human feature checklist plus the 320px
  recognition test.
- A low similarity score may trigger a reference review; a high score never
  overrides a wrong structure.

## Automated QA

`loomsci_video assets-qa` checks the machine-checkable subset:

```text
XML, viewBox, forbidden elements, text, external references,
part ids, group count, path count, gradient/filter count
```

It cannot approve visual quality. Human review remains required.
