# Audio + illustration information contract

This is not a "high-school simplification" rule. It is a medium rule.

A one-minute spoken track cannot carry dense algebra, even for expert listeners.
Some information belongs to sound, some belongs to the image, and some belongs
in the paper rather than the video.

## Audio track

Put in narration:

- what changed;
- why it matters;
- the causal chain;
- one or two numbers with units;
- uncertainty, boundary and comparison;
- the question the next shot answers.

Do not read equations, variable assignments, or algebra aloud. Translate a
formula into the relationship it describes.

## Image track

Put in the visual:

- topology and structure;
- state before/after;
- parts and their relationships;
- spatial order, alignment and motion;
- a measured comparison when it is the claim;
- uncertainty or boundaries when they can be drawn.

Do not use a chart as decoration. A chart must answer a named visual question
with a real quantity and axis meaning.

## Shot contract

Every shot carries:

```json
{
  "visual_function": "anomaly | structure | evidence | mechanism | boundary | payoff",
  "visual_question": "the question this image answers",
  "direction": "what changes in the image"
}
```

A data chart is appropriate when `visual_question` asks for a measured
comparison or distribution. A quantum computer, graph, lattice or molecule is
appropriate for structure or mechanism questions.

## Formula policy

A formula may be shown as a visual relationship, curve, level diagram or
comparison. It is not read aloud. If the exact algebra matters, link the paper
and keep it out of the one-minute audio.

## QC

- formula-like narration: warning / rewrite;
- chart without a numeric question: warning;
- asset whose shape does not answer `visual_question`: review;
- text baked into an asset: fail.
