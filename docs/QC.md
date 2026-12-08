# QC contract

## Blocking

- hook missing expected/observed/question;
- narration not English in V1;
- any text-only shot;
- non-text pixel ratio below threshold;
- motion delta below threshold;
- subtitle incomplete;
- A/V desync beyond tolerance;
- black/silent frame;
- unapproved or invalid SVG asset;
- technical timeout or non-finite duration.

## Warnings

- duration outside 55–75s;
- duration above 120s (`long_form`); review content first, do not truncate
  mechanically;
- unusually short duration below 40s;
- card/label overlap;
- dense labels;
- low scene variety;
- uncommon asset gap.

## Required output

```text
video.mp4
subtitles.srt
script.md
story.json
scene.json
storyboard.png
qc.json
```

## Duration authority

`ffprobe` measured duration is authoritative; planner estimates are advisory.
