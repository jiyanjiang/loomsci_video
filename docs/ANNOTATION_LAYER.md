# Video annotation layer

Annotations are **not part of SVG assets**. SVG files are standard scientific
components; axis labels, units, callouts and per-shot notes belong to the video
layer and may change from one video to the next.

## Shot field

```json
"annotations": [
  {
    "text": "radius $r$",
    "x": 960,
    "y": 835,
    "role": "x_label",
    "size": 25,
    "align": "center",
    "valign": "top"
  },
  {
    "text": "cut fraction",
    "x": 525,
    "y": 540,
    "role": "y_label",
    "size": 25,
    "rotate": 90
  },
  {
    "text": "measurable",
    "x": 1240,
    "y": 330,
    "role": "callout",
    "size": 22,
    "align": "right"
  }
]
```

Fields:

```text
text        plain text or $...$ math
x, y        frame coordinates
role        x_label | y_label | unit | callout | note
color       optional #RRGGBB
size        optional, 10..80
align       left | center | right
valign      top | middle | bottom
rotate      degrees
line_to     optional [x, y] leader endpoint
line_from   optional [x, y] leader start
```

## Rules

- No text is added to the SVG source.
- Annotations render after assets and charts, before the fixed title/subtitle.
- Math uses Matplotlib mathtext through the same rich-text helper.
- Per-shot annotations live in the story/shot JSON, so the same standard SVG can
  be reused with different labels.
- Chart labels and units can come from the `chart` spec; generic illustration
  labels use this annotation layer.

## Why

The same `phys.wave` component can be:

```text
a spectrum
a population curve
a loss curve
an oscillation
```

The SVG should stay generic. The video layer decides what the axes mean in this
specific film.
