# Video identity and artifact layout

## Decision

Use both a run ID and a content-derived video ID.

```text
run_id    unique execution instance (timestamp + nonce)
video_id  stable, human-readable content identity
```

`video_id`:

```text
lsc-{source_slug}-{lang}-{content_hash8}
```

Example:

```text
lsc-arxiv-2612.06423-en-4f9a1c2e
```

`run_id` is used to isolate a render:

```text
runs/20261207-223000-4f9a1c2e/
```

## Artifact names

Inside a run directory:

```text
<video_id>_video.mp4
<video_id>_subtitles.srt
<video_id>_script.md
<video_id>_story.json
<video_id>_scene.json
<video_id>_storyboard.png
<video_id>_qc.json
<video_id>_poster.jpg
```

The run directory is the primary boundary; the ID makes artifacts portable
when copied into a flat directory.

## Rules

- `video_id` must be filesystem-safe.
- `run_id` is unique even for identical content.
- Reusing a cached render requires the same `video_id` + prompt/scene version.
- Do not derive identity only from the arXiv ID; language and content version
  matter.
