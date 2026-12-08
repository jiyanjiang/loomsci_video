# Offline testing

Goal: the public test suite and a repeatable smoke test must run without API
keys, network access, or TTS services.

## Current state

M1 currently has offline unit tests for matrix, SVG components, scene keyframes
and duration policy. A full-pipeline offline smoke script is a later milestone.

## Planned fixtures

```text
tests/fixtures/arxiv-2612.06423.json   source metadata + abstract
tests/fixtures/story-en.json           known-good story
tests/fixtures/scene-en.json           known-good scene
tests/fixtures/voice-en.wav            silent or pre-rendered local audio
```

## Planned commands

```bash
loomsci_video selfcheck --offline
python -m unittest discover -s tests
```

The offline path will inject fake LLM and TTS providers. Tests must never call
an external API by default.
